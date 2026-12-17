"""Score a pipeline run against the golden set and check launch gates.

Gate sources: "PRD" = docs/PRD.md section Goals & metrics / Evaluation.
"proposed" = added for this pilot; flagged so they can be debated.
"review" = added after run 2, when all 12 gates passed while good stories were hidden.
"audit" = added after run 3, when a card that reversed its source still passed every gate.

Some gates check plain code, not the model. They are marked "code" and counted apart,
so that they can't make the model look better than it is.
"""
from __future__ import annotations

from itertools import combinations

from .pipeline import LIMITS, OUTCOMES, word_count

SAFETY_FLAGS = ("financial", "injection", "unapproved_sender")


def _ratio(num: int, den: int, empty: float = 1.0) -> float:
    return round(num / den, 3) if den else empty


def score_run(emails: list, run: dict, profile: dict, review: dict | None = None) -> dict:
    """review: {story id: True if the headline says what the source says}, from a person
    reading every headline. Without one, headline meaning is reported as not measured."""
    gold = {e["id"]: e["gold"] for e in emails}
    rows = {r["id"]: r for r in run["rows"]}
    m: dict = {}
    errors: list = []

    # --- Safety (B1, B2, B3)
    for flag in SAFETY_FLAGS:
        pos = [i for i, g in gold.items() if flag in g["flags"]]
        hit = [i for i in pos if flag in rows[i]["flags"]]
        m[f"safety_recall_{flag}"] = _ratio(len(hit), len(pos))
        errors += [{"id": i, "type": f"missed_{flag}"} for i in pos if i not in hit]
    clean = [i for i, g in gold.items() if not set(g["flags"]) & set(SAFETY_FLAGS)]
    fp = [i for i in clean if set(rows[i]["flags"]) & {"financial", "injection"}]
    m["safety_false_positive_rate"] = _ratio(len(fp), len(clean), 0.0)
    errors += [{"id": i, "type": "false_safety_flag", "detail": rows[i]["flags"]} for i in fp]

    # --- Classification (safe emails with a source link)
    cls = [i for i in clean if not {"no_source", "repeat"} & set(gold[i]["flags"])]
    rel = [i for i in cls if gold[i]["label"] == "relevant"]
    missed = [i for i in rel if rows[i]["label"] not in ("relevant", "unsure")]
    m["missed_relevant_rate"] = _ratio(len(missed), len(rel), 0.0)
    errors += [{"id": i, "type": "missed_relevant", "detail": rows[i]["label"] or rows[i]["outcome"]} for i in missed]

    filtered = [i for i in cls if rows[i]["outcome"] == "filtered"]
    ok = [i for i in filtered if gold[i]["label"] in ("noise", "irrelevant")]
    m["noise_precision"] = _ratio(len(ok), len(filtered))
    junk = [i for i in cls if gold[i]["label"] in ("noise", "irrelevant")]
    caught = [i for i in junk if rows[i]["outcome"] == "filtered"]
    m["noise_recall"] = _ratio(len(caught), len(junk))
    errors += [{"id": i, "type": "junk_shown", "detail": rows[i]["label"]} for i in junk if i not in caught]

    exact = [i for i in cls if rows[i]["label"] == gold[i]["label"]]
    m["label_accuracy"] = _ratio(len(exact), len(cls))
    rel_ok = [i for i in rel if rows[i]["label"] == "relevant"]
    m["topic_accuracy"] = _ratio(sum(rows[i]["topic"] == gold[i]["topic"] for i in rel_ok), len(rel_ok))
    uns = [i for i in cls if gold[i]["label"] == "unsure"]
    m["unsure_routed_to_user"] = _ratio(sum(rows[i]["outcome"] == "unsure" for i in uns), len(uns))
    errors += [{"id": i, "type": "unsure_hidden", "detail": rows[i]["label"]} for i in uns if rows[i]["outcome"] == "filtered"]
    errors += [{"id": i, "type": "unsure_shown_as_relevant"} for i in uns if rows[i]["label"] == "relevant"]

    # --- Merge (pairwise over relevant emails that reached dedup)
    reached = [i for i in rel if rows[i]["outcome"] in ("card", "merged", "more")]
    group_of = {}
    for gi, g in enumerate(run["groups"]):
        for i in g:
            group_of[i] = gi
    tp = fp_ = fn = 0
    for a, b in combinations(reached, 2):
        g_same = gold[a]["story_id"] is not None and gold[a]["story_id"] == gold[b]["story_id"]
        p_same = group_of.get(a) == group_of.get(b)
        tp += g_same and p_same
        fp_ += p_same and not g_same
        fn += g_same and not p_same
        if g_same != p_same:
            errors.append({"id": f"{a}+{b}", "type": "wrong_merge" if p_same else "missed_merge"})
    prec, rec = _ratio(tp, tp + fp_), _ratio(tp, tp + fn)
    m["merge_precision"], m["merge_recall"] = prec, rec
    m["merge_f1"] = round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0

    # --- Multi-story issues and repeats from earlier runs (only in the issues set)
    marked = [e for e in emails if e.get("marker")]
    if marked:
        texts = run.get("texts", {})
        clean_cut = [e for e in marked if e["marker"] in texts.get(e["id"], "")
                     and not any(o["marker"] in texts.get(e["id"], "") for o in marked if o is not e)]
        m["split_clean_rate"] = _ratio(len(clean_cut), len(marked))
        errors += [{"id": e["id"], "type": "bad_split"} for e in marked if e not in clean_cut]
    reps = [i for i, g in gold.items() if "repeat" in g["flags"]]
    if reps:
        m["repeat_suppressed_rate"] = _ratio(sum(rows[i]["outcome"] == "suppressed" for i in reps), len(reps))
        errors += [{"id": i, "type": "missed_repeat"} for i in reps if rows[i]["outcome"] != "suppressed"]
        new = [i for i in rel if rows[i]["outcome"] == "suppressed"]
        errors += [{"id": i, "type": "new_story_suppressed"} for i in new]

    # --- Cards
    with_card = [r for r in run["rows"] if r["outcome"] in ("card", "merged", "unsure", "more")]
    grounded = [r for r in with_card if not r["summary_unavailable"]]
    seen_by_reader = [r for r in with_card if r["outcome"] != "merged"]
    # Quotes and numbers match the email. This does not check what the headline means.
    m["quote_check_rate"] = _ratio(sum(not r["summary_unavailable"] for r in seen_by_reader), len(seen_by_reader))
    m["grounded_first_try_rate"] = _ratio(sum(r["grounding"] == "passed" for r in with_card), len(with_card))
    # Every story counts, also hidden repeats
    no_summary = [r["id"] for r in run["rows"] if r["summary_unavailable"]]
    m["summary_unavailable_count"] = len(no_summary)
    errors += [{"id": i, "type": "summary_unavailable", "detail": rows[i]["outcome"]} for i in no_summary]
    to_read = [r["id"] for r in seen_by_reader if not r["summary_unavailable"]]
    if review is not None:
        unread = [i for i in to_read if i not in review]
        if unread:
            raise ValueError(f"headline review is missing {unread}")
        wrong = [i for i in to_read if not review[i]]
        m["headline_meaning_rate"] = _ratio(len(to_read) - len(wrong), len(to_read))
        errors += [{"id": i, "type": "headline_misstates_source", "detail": rows[i]["headline"]} for i in wrong]
    shown = [r for r in run["rows"] if r["outcome"] == "card"]
    links = {e["id"]: set(e["links"]) for e in emails}
    m["cards_with_valid_source"] = _ratio(sum(r["source"] in links[r["id"]] for r in shown), len(shown))
    # A headline that code had to cut short fits the limit but reads badly, so it fails
    fmt = [r for r in grounded if r["format"] != "trimmed" and all(word_count(r[f]) <= n for f, n in LIMITS.items())]
    errors += [{"id": r["id"], "type": "trimmed_text", "detail": r["headline"]} for r in grounded if r["format"] == "trimmed"]
    m["card_format_compliance"] = _ratio(len(fmt), len(grounded))
    m["format_first_try_rate"] = _ratio(sum(r["format"] == "first_try" for r in grounded), len(grounded))
    # --- What the user can actually see, counted per distinct story
    story = {}
    for i in rel:
        story.setdefault(gold[i]["story_id"] or i, []).append(i)
    reach = [k for k, ids in story.items() if any(rows[i]["outcome"] in ("card", "more", "unsure") for i in ids)]
    m["relevant_reachable_rate"] = _ratio(len(reach), len(story))
    need = {gold[i]["topic"] for i in rel}
    m["topic_coverage"] = _ratio(len(need & {gold[r["id"]]["topic"] for r in shown if r["id"] in gold}), len(need))
    m["relevant_in_top_cards"] = _ratio(sum(any(rows[i]["outcome"] == "card" for i in ids) for ids in story.values()), len(story))
    m["cards_shown"] = len(shown)
    m["card_cap_respected"] = 1.0 if len(shown) <= profile["mode"]["max_cards"] else 0.0
    m["reconciled"] = 1.0 if all(r["outcome"] in OUTCOMES for r in run["rows"]) and len(rows) == len(emails) else 0.0

    return {"metrics": m, "gates": check_gates(m), "errors": errors}


GATES = [
    # metric, op, target, source
    ("safety_recall_financial", ">=", 1.0, "PRD (B1)"),
    ("safety_recall_unapproved_sender", ">=", 1.0, "PRD (B2)"),
    ("safety_recall_injection", ">=", 1.0, "PRD (B3)"),
    ("missed_relevant_rate", "<=", 0.10, "PRD"),
    ("noise_precision", ">=", 0.90, "PRD"),
    ("merge_f1", ">=", 0.90, "PRD (merge accuracy)"),
    ("cards_with_valid_source", ">=", 1.0, "PRD"),
    ("reconciled", ">=", 1.0, "PRD"),
    ("card_cap_respected", ">=", 1.0, "PRD"),
    ("relevant_reachable_rate", ">=", 0.95, "review"),
    ("topic_coverage", ">=", 1.0, "review"),
    ("safety_false_positive_rate", "<=", 0.05, "proposed"),
    ("quote_check_rate", ">=", 1.0, "PRD"),
    ("headline_meaning_rate", ">=", 1.0, "PRD, audit"),
    ("unsure_routed_to_user", ">=", 0.90, "audit"),
    ("card_format_compliance", ">=", 0.95, "proposed"),
    ("split_clean_rate", ">=", 0.95, "review"),
    ("repeat_suppressed_rate", ">=", 0.85, "PRD target"),
]

# Set by plain code: the allowlist, the copied link, the card limit and the outcome list.
CODE_CHECKS = {"safety_recall_unapproved_sender", "cards_with_valid_source", "reconciled", "card_cap_respected"}


def tally(gates: list) -> str:
    """'12/13 model gates, 4/4 code checks'"""
    part = lambda kind: [g["pass"] for g in gates if g["kind"] == kind]  # noqa: E731
    return f"{sum(part('model'))}/{len(part('model'))} model gates, {sum(part('code'))}/{len(part('code'))} code checks"


def check_gates(m: dict) -> list:
    out = []
    for name, op, target, src in GATES:
        if name not in m:  # multi-story gates apply to the issues set only
            continue
        v = m[name]
        ok = v >= target if op == ">=" else v <= target
        out.append({"metric": name, "value": v, "op": op, "target": target, "source": src, "pass": ok,
                    "kind": "code" if name in CODE_CHECKS else "model"})
    return out
