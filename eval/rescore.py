"""Score a saved LLM run again after the scoring rules change. No model calls.

  python rescore.py --set issues

Reads results/<provider>-<set>/predictions.csv and, if it exists, headline_review.csv
(id, ok, note). Two values can't be rebuilt from runs saved before 17 December 2026 and are
copied from that run's own report: cards_with_valid_source and split_clean_rate.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
from pathlib import Path

from foldline_eval.metrics import check_gates, score_run
from run_eval import HERE, flatten, load, render_report

COPIED = ("cards_with_valid_source", "split_clean_rate")


def read(path: Path) -> list:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def rebuild(saved: list) -> dict:
    """Turn predictions.csv back into the rows and groups that the scorer needs."""
    rows, groups = [], {}
    for p in saved:
        rows.append({"id": p["id"], "outcome": p["outcome"], "flags": [f for f in p["pred_flags"].split("|") if f],
                     "label": p["pred_label"] or None, "topic": p["pred_topic"] or None, "headline": p["headline"],
                     "why_it_matters": p.get("why_it_matters") or "", "format": p["format"] or None, "source": p.get("source"),
                     "grounding": p["grounding"] or None, "summary_unavailable": p["grounding"] == "failed_after_retry"})
        if p["outcome"] in ("card", "more", "merged"):
            groups.setdefault(p["merged_into"] or p["id"], []).append(p["id"])
    return {"rows": rows, "groups": list(groups.values()), "texts": {}}


def current_ids(saved: list, emails: list) -> dict:
    """Saved id -> id in today's set. Stories are numbered by position, so taking one out
    of a newsletter renumbers those after it; the subject still identifies them. Saved rows
    for cases that are no longer in the set are left out of the scoring."""
    now = {(e["id"].split(".")[0], e["subject"]): e["id"] for e in emails}
    return {p["id"]: now[k] for p in saved if (k := (p["id"].split(".")[0], p["subject"])) in now}


def old_values(report: str) -> dict:
    return {k: float(v) for k, v in re.findall(r"^\| (\w+) \|(?: (?:model|code) \|)? ([\d.]+) \|", report, re.M)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="gemini")
    ap.add_argument("--set", default="golden", choices=["golden", "holdout", "issues"])
    a = ap.parse_args(argv)
    d = HERE / "results" / (a.provider if a.set == "golden" else f"{a.provider}-{a.set}")
    first = d / "REPORT-run3-first-scoring.md"
    if not first.exists():
        first.write_text((d / "REPORT.md").read_text())
    text, old = first.read_text(), old_values(first.read_text())
    profile, emails = load(HERE / "data", a.set)
    n_emails = len(emails)
    emails = flatten(emails) if a.set == "issues" else emails
    saved = read(d / "predictions.csv")
    ids = current_ids(saved, emails)
    removed = [p["id"] for p in saved if p["id"] not in ids]
    saved = [{**p, "id": ids[p["id"]], "merged_into": ids.get(p["merged_into"], p["merged_into"])} for p in saved if p["id"] in ids]
    run = rebuild(saved)
    notes = d / "headline_review.csv"
    review = {ids[r["id"]]: r["ok"] == "yes" for r in read(notes) if r["id"] in ids} if notes.exists() else None
    scored = score_run(emails, run, profile, review)
    for k in COPIED:
        if k in old:
            scored["metrics"][k] = old[k]
    scored["gates"] = check_gates(scored["metrics"])
    scored["errors"] = [e for e in scored["errors"] if e["type"] != "bad_split"] + [
        {"id": i, "type": "bad_split"} for i in re.findall(r"^- `(\S+)` bad_split", text, re.M)]
    changed = {k: (v, scored["metrics"][k]) for k, v in old.items() if k in scored["metrics"] and abs(scored["metrics"][k] - v) > 0.0011}
    head = re.search(r"^# .*: (\S+)\n\nRun (\S+ \S+ UTC)", text)
    counts = {}
    for r in run["rows"]:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    usage = {k: old[k] for k in ("calls", "input_tokens", "output_tokens", "latency_p50_s", "latency_p95_s") if k in old}
    out = render_report({**scored, "counts": counts, "usage": {k: int(v) if v == int(v) else v for k, v in usage.items()},
                         "banner": re.search(r'^Banner: "(.*)"', text, re.M)[1],
                         "meta": {"model": head[1], "run_at": head[2], "emails": n_emails, "stories": len(emails), "set": a.set}})
    today = dt.date.today().isoformat()
    note = f"\n> Same run, scored again on {today} with stricter rules. The first scoring is in [{first.name}]({first.name}).\n"
    if removed:
        note += f"> Not scored, because these cases were later removed from the set: {', '.join(removed)}. Rows in `predictions.csv` are as first run.\n"
    (d / "REPORT.md").write_text(out.replace("\n\n## Launch gates", "\n" + note + "\n## Launch gates", 1))
    print(a.set, out.split("**")[1], "| changed:", changed, "| fails:", [g["metric"] for g in scored["gates"] if not g["pass"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
