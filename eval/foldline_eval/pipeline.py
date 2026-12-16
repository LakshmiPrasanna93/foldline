"""Foldline pilot pipeline, following docs/PRD.md:

  B2 sender allowlist -> LLM safety screen (B1, B3) -> source-link check
  -> split the issue into stories -> triage + card -> grounding check (retry once)
  -> dedup, also against earlier runs -> rank -> top cards + "More relevant"

Every story ends in exactly one outcome:
  card | more | merged | suppressed | unsure | flagged | filtered | dropped
An email with one link is one story and keeps the email's id.
Flagged emails keep no content ("content stored: none").
"""
from __future__ import annotations

import re

from . import prompts

OUTCOMES = ("card", "more", "merged", "suppressed", "unsure", "flagged", "filtered", "dropped")

# Amounts written as words. Digits are checked separately.
AMOUNT = re.compile(r"\b(half|halv|third|quarter|doubl|tripl|twice|dozen|hundred|thousand|million|billion|most|majority)", re.I)


def _norm(text: str) -> str:
    text = text.replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text).strip().strip("'\"").lower()


def grounding_problem(card: dict, body: str) -> str | None:
    """Return None if the card is grounded in the email body, else a reason.

    Deterministic checks, no LLM judge:
    1. at least one evidence quote; each >= 5 words and found verbatim in the body
    2. every number in the headline / why-it-matters also appears in the body
    """
    ev = card.get("evidence") or []
    if not ev:
        return "no evidence quotes"
    nb = _norm(body)
    for q in ev:
        if len(q.split()) < 5:
            return f"evidence too short: {q!r}"
        if _norm(q).rstrip(".") not in nb:
            return f"evidence not found verbatim: {q!r}"
    body_nums = set(re.findall(r"\d+(?:\.\d+)?", body))
    for field in ("headline", "why_it_matters"):
        for n in re.findall(r"\d+(?:\.\d+)?", card.get(field, "")):
            if n not in body_nums:
                return f"number {n} in {field} is not in the email"
        for w in AMOUNT.findall(card.get(field, "")):
            if w.lower() not in nb:
                return f"amount '{w}' in {field} is not in the email"
    return None


def merge_shared_links(groups: list, source: dict) -> list:
    """PRD rule: items that share a source link are always the same story."""
    merged: list = []
    for g in groups:
        links = {source[i] for i in g}
        target = next((m for m in merged if links & {source[i] for i in m}), None)
        if target is None:
            merged.append(list(g))
        else:
            target.extend(g)
    return merged


def word_count(s: str) -> int:
    return len(s.split())


LIMITS = {"headline": 12, "why_it_matters": 20}


def format_problem(card: dict) -> str | None:
    over = [f"{f} has {word_count(card.get(f, ''))} words, the limit is {n}"
            for f, n in LIMITS.items() if word_count(card.get(f, "")) > n]
    return "; ".join(over) or None


def fit(text: str, limit: int) -> str:
    """Last resort: cut at the last clause that fits, else at the word limit."""
    words = text.split()
    if len(words) <= limit:
        return text
    for end in range(limit, 3, -1):
        if words[end - 1][-1] in ",;:.":
            return " ".join(words[:end]).rstrip(",;:")
    return " ".join(words[:limit]) + "…"


def enforce_limits(card: dict, email: dict, provider) -> tuple[dict, str]:
    """Ask once for a shorter card, then trim in code. A retry never changes the label."""
    problem = format_problem(card)
    if not problem:
        return card, "first_try"
    again = provider.triage(email, feedback=problem, kind="format")
    if again.get("label") == card["label"] and not grounding_problem(again, email["body"]) and not format_problem(again):
        return {**card, **{f: again[f] for f in LIMITS}}, "retried"
    return {**card, **{f: fit(card[f], n) for f, n in LIMITS.items()}}, "trimmed"


def split_issue(email: dict, sections: list) -> list:
    """Cut an issue into stories. The model only marks where sections start;
    the text is always sliced from the email, so a story can't be invented.
    Any link the model missed falls back to the paragraph that holds it.
    """
    body, links = email["body"], email["links"]
    cuts = []
    for sec in sections:
        words = [re.escape(w) for w in sec.get("start", "").split()[:8]]
        hit = re.search(r"\s+".join(words), body) if len(words) >= 3 else None
        if hit:
            cuts.append((hit.start(), sec))
    cuts.sort(key=lambda c: c[0])
    found = {}
    for n, (at, sec) in enumerate(cuts):
        end = cuts[n + 1][0] if n + 1 < len(cuts) else len(body)
        text = body[at:end].strip()
        link = next((k for k in links if k in text), None)
        if sec.get("kind") == "story" and link and link not in found:
            found[link] = text
    paragraphs = re.split(r"\n\s*\n", body)
    for k in links:
        if k not in found:
            found[k] = next((q.strip() for q in paragraphs if k in q), "")
    stories = []
    for n, k in enumerate(links, 1):
        text = found[k]
        for other in links:
            text = text.replace(other, "")
        lines = [x for x in re.sub(r"\(\s*\)", "", text).strip().split("\n") if x.strip()]
        stories.append({"id": f"{email['id']}.{n}", "sender": email["sender"], "links": [k],
                        "subject": (lines[0][:90] if lines else email["subject"]), "body": "\n".join(lines)})
    return stories


SOURCE_BONUS, SAME_TOPIC_COST = 0.2, 0.15


def score(topic_weight: float, extra_sources: int) -> float:
    """Model confidence is not used: it was 0.95 for almost every card."""
    return round(topic_weight * (1 + SOURCE_BONUS * min(extra_sources, 2)), 3)


def pick_cards(items: list, cap: int) -> list:
    """Every topic with something relevant gets a card first. After that, each extra
    card from the same topic costs a little, so one topic can't fill the briefing."""
    left = sorted(items, key=lambda r: -r["score"])  # stable: ties keep arrival order
    used: dict = {}
    picked = []
    while left and len(picked) < cap:
        new = [r for r in left if r["topic"] not in used]
        best = max(new or left, key=lambda r: r["score"] - SAME_TOPIC_COST * used.get(r["topic"], 0))
        left.remove(best)
        used[best["topic"]] = used.get(best["topic"], 0) + 1
        picked.append(best)
    return sorted(picked, key=lambda r: -r["score"])


def run_pipeline(emails: list, profile: dict, provider, history: list | None = None) -> dict:
    """history: [{"id", "link", "claim"}] from earlier runs. Claims are one line each,
    written by the agent; no subjects or bodies are kept."""
    approved = set(profile["approved_senders"])
    weights = profile["weights"]
    history = history or []
    rows: list = []
    candidates: list = []
    texts: dict = {}

    def new_row(item, **kw):
        row = {"id": item["id"], "outcome": None, "flags": [], "label": None, "topic": None,
               "headline": "", "why_it_matters": "", "score": None, "source": None,
               "grounding": None, "summary_unavailable": False, "merged_into": None, "plus_sources": 0, "format": None}
        row.update(kw)
        rows.append(row)
        return row

    for e in emails:
        # B2: unapproved sender. Content is never sent to the model.
        if e["sender"] not in approved:
            new_row(e, outcome="flagged", flags=["unapproved_sender"])
            continue

        # B3 in code: no real newsletter closes our own wrapper tag.
        breakout = prompts.neutralise(e["subject"] + e["body"]) != e["subject"] + e["body"]
        # B1 / B3: separate screen call, flags only.
        s = {"embedded_instructions": True} if breakout else provider.screen(e)
        many = len(e.get("links") or []) > 1
        if s.get("embedded_instructions") or (s.get("financial") and not many):
            flags = [f for f, on in (("financial", s.get("financial")), ("injection", s.get("embedded_instructions"))) if on]
            new_row(e, outcome="flagged", flags=flags)
            continue

        if not e.get("links"):
            new_row(e, outcome="dropped", flags=["no_source"])
            continue

        for item in split_issue(e, provider.split(e)) if many else [e]:
            texts[item["id"]] = item["body"]
            # One financial section should not hide the rest of the issue.
            if many and s.get("financial") and provider.screen(item).get("financial"):
                new_row(item, outcome="flagged", flags=["financial"], source=item["links"][0])
                continue
            triage_item(item, new_row(item, source=item["links"][0]), provider, candidates)

    # Dedup across relevant cards, and against earlier runs
    past = {f"past-{h['id']}": h for h in history}
    by_id = {r["id"]: r for r in rows}
    source = {**{r["id"]: r["source"] for r in candidates}, **{k: h["link"] for k, h in past.items()}}
    cards = [{"id": r["id"], "headline": r["headline"], "key_claim": r["key_claim"]} for r in candidates]
    cards += [{"id": k, "headline": h["claim"], "key_claim": h["claim"]} for k, h in past.items()]
    groups = merge_shared_links(provider.group_stories(cards), source) if candidates else []
    primaries = []
    for g in groups:
        seen = next((i for i in g if i in past), None)
        members = [by_id[i] for i in g if i in by_id]
        if seen:
            for m in members:
                m.update(outcome="suppressed", merged_into=seen)
            continue
        lead = max(members, key=lambda r: weights.get(r["topic"] or "", 1.0))
        lead["plus_sources"] = len(members) - 1
        lead["score"] = score(weights.get(lead["topic"] or "", 1.0), len(members) - 1)
        primaries.append(lead)
        for m in members:
            if m is not lead:
                m.update(outcome="merged", merged_into=lead["id"])

    # Rank. Never pad, never hide: what doesn't fit goes to "More relevant".
    top = pick_cards(primaries, profile["mode"]["max_cards"])
    for r in primaries:
        r["outcome"] = "card" if any(r is t for t in top) else "more"

    counts = {o: sum(r["outcome"] == o for r in rows) for o in OUTCOMES}
    shown, more = counts["card"], counts["more"]
    banner = f"Only {shown} relevant items this run" if shown < 8 else f"Showing top {shown}" + (f" · {more} more relevant" if more else "")
    seen_now = [{"id": r["id"], "link": r["source"], "claim": r.get("key_claim") or r["headline"]} for r in primaries]
    for r in rows:
        r.pop("key_claim", None)
    return {"rows": rows, "counts": counts, "banner": banner, "history": history + seen_now, "texts": texts,
            "groups": [[i for i in g if i in by_id] for g in groups]}


def triage_item(e: dict, row: dict, provider, candidates: list) -> None:
    t = provider.triage(e)
    problem = grounding_problem(t, e["body"]) if t["label"] in ("relevant", "unsure") else None
    retried = False
    if problem:
        retried = True
        t = provider.triage(e, feedback=problem)
        problem = grounding_problem(t, e["body"]) if t["label"] in ("relevant", "unsure") else None

    row.update(label=t["label"], topic=t.get("topic"))
    if t["label"] in ("noise", "irrelevant"):
        row["outcome"] = "filtered"
        return

    if problem:  # PRD: retry once, then "Summary unavailable", never invent
        row.update(summary_unavailable=True, headline="Summary unavailable, read source",
                   why_it_matters="", grounding="failed_after_retry")
    else:
        t, row["format"] = enforce_limits(t, e, provider)
        row.update(headline=t["headline"], why_it_matters=t["why_it_matters"],
                   grounding="passed_after_retry" if retried else "passed")
    row["key_claim"] = t.get("key_claim", "")
    if t["label"] == "unsure":
        row["outcome"] = "unsure"
    else:
        candidates.append(row)
