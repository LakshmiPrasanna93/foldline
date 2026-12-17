"""Run the Foldline pilot eval.

  python run_eval.py --provider baseline            # no key needed
  python run_eval.py --provider claude              # needs ANTHROPIC_API_KEY
  python run_eval.py --provider claude --model claude-sonnet-5-5 --price-in 3 --price-out 15

Writes results/<provider>/{results.json, predictions.csv, REPORT.md}.
Exit code 1 if any gate fails and --strict is set (use in CI).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from foldline_eval.metrics import score_run, tally  # noqa: E402
from foldline_eval.pipeline import run_pipeline  # noqa: E402
from foldline_eval.providers import PRESETS, make_provider  # noqa: E402


SETS = {"golden": "golden_emails.jsonl", "holdout": "holdout_emails.jsonl", "issues": "issues.jsonl"}


def load(data_dir: Path, name: str = "golden"):
    profile = json.loads((data_dir / "profile.json").read_text())
    emails = [json.loads(l) for l in (data_dir / SETS[name]).read_text().splitlines() if l.strip()]
    return profile, emails


def flatten(issues: list) -> list:
    """One gold row per story, with the ids the pipeline gives them. An issue that
    should be flagged as a whole keeps one row."""
    out = []
    for e in issues:
        if e["flags"]:
            out.append({"id": e["id"], "subject": e["subject"], "links": e["links"],
                        "gold": {"label": None, "topic": None, "flags": e["flags"], "story_id": None}})
            continue
        for n, s in enumerate(e["stories"], 1):
            start = e["body"].index(s["link"])
            section = next(q for q in reversed(e["body"][:start].split("\n\n")) if "\n" in q)
            out.append({"id": f"{e['id']}.{n}", "subject": section.split("\n")[0], "links": [s["link"]],
                        "marker": section.split("\n")[1].split(" (http")[0][:40].strip(), "gold": {k: s[k] for k in ("label", "topic", "flags", "story_id")}})
    return out


def align(gold: list, run: dict) -> dict:
    """A story the pipeline lost gets a row that fails reconciliation; extra rows are dropped."""
    rows = {r["id"]: r for r in run["rows"]}
    blank = {k: None for k in run["rows"][0]} | {"outcome": "lost", "flags": [], "headline": "", "why_it_matters": "", "summary_unavailable": False}
    return {**run, "rows": [rows.get(e["id"], {**blank, "id": e["id"]}) for e in gold]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="baseline",
                    choices=["baseline", "claude", *PRESETS, "openai-compat"],
                    help="gemini / groq / openrouter use free-tier OpenAI-compatible APIs")
    ap.add_argument("--model", help="defaults: claude-haiku-5-5, or the preset's model")
    ap.add_argument("--base-url", help="only for --provider openai-compat")
    ap.add_argument("--rpm", type=float, default=0, help="max requests per minute (use ~10 on free tiers)")
    ap.add_argument("--data", default=str(HERE / "data"))
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--price-in", type=float, help="USD per million input tokens (optional)")
    ap.add_argument("--price-out", type=float, help="USD per million output tokens (optional)")
    ap.add_argument("--set", default="golden", choices=list(SETS), help="holdout = single-story emails; issues = long multi-story newsletters")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)

    profile, emails = load(Path(a.data), a.set)
    provider = make_provider(a.provider, profile, a.model, base_url=a.base_url, rpm=a.rpm)
    n_emails = len(emails)
    if a.set == "issues":
        history = json.loads((Path(a.data) / "issues_history.json").read_text())
        run = run_pipeline([{k: e[k] for k in ("id", "sender", "subject", "body", "links")} for e in emails], profile, provider, history)
        emails = flatten(emails)
        run = align(emails, run)
    else:
        run = run_pipeline([{k: v for k, v in e.items() if k != "gold"} for e in emails], profile, provider)
    scored = score_run(emails, run, profile)
    usage = provider.usage.as_dict()
    if a.price_in is not None and a.price_out is not None:
        usage["est_cost_usd"] = round(usage["input_tokens"] / 1e6 * a.price_in + usage["output_tokens"] / 1e6 * a.price_out, 4)

    meta = {
        "provider": a.provider,
        "model": "keyword-rules" if a.provider == "baseline" else provider.model,
        "run_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "emails": n_emails,
        "stories": len(emails),
        "set": a.set,
    }
    out_dir = Path(a.out) / (a.provider if a.set == "golden" else f"{a.provider}-{a.set}")
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {"meta": meta, "usage": usage, "counts": run["counts"], "banner": run["banner"], **scored, "rows": run["rows"]}
    (out_dir / "results.json").write_text(json.dumps(result, indent=2))
    write_predictions(out_dir / "predictions.csv", emails, run["rows"])
    (out_dir / "REPORT.md").write_text(render_report(result))

    print(f"{meta['model']}: {tally(scored['gates'])} pass -> {out_dir / 'REPORT.md'}")
    return 1 if a.strict and not all(g["pass"] for g in scored["gates"]) else 0


def write_predictions(path: Path, emails: list, rows: list):
    gold = {e["id"]: e for e in emails}
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "subject", "gold_label", "gold_flags", "gold_story", "outcome", "format", "pred_label",
                    "pred_flags", "pred_topic", "score", "headline", "grounding", "merged_into", "why_it_matters", "source"])
        for r in rows:
            g = gold[r["id"]]["gold"]
            w.writerow([r["id"], gold[r["id"]]["subject"], g["label"], "|".join(g["flags"]), g["story_id"],
                        r["outcome"], r["format"], r["label"], "|".join(r["flags"]), r["topic"], r["score"], r["headline"],
                        r["grounding"], r["merged_into"], r["why_it_matters"], r.get("source")])


def render_report(res: dict) -> str:
    meta, gates, m = res["meta"], res["gates"], res["metrics"]
    lines = [
        f"# Foldline pilot eval: {meta['model']}",
        "",
        f"Run {meta['run_at']} · {meta['emails']} fictional emails, {meta['stories']} stories ({meta['set']} set) · **{tally(gates)} pass**",
        "",
        "## Launch gates",
        "| Metric | Checks | Value | Target | Source | Result |",
        "|---|---|---|---|---|---|",
    ]
    for g in gates:
        lines.append(f"| {g['metric']} | {g['kind']} | {g['value']} | {g['op']} {g['target']} | {g['source']} | {'✅' if g['pass'] else '❌'} |")
    if "headline_meaning_rate" not in m:
        lines.append("| headline_meaning_rate | model | not measured | >= 1.0 | PRD, audit | needs a person to read the headlines |")
    lines += ["", "## Other metrics", "| Metric | Value |", "|---|---|"]
    gated = {g["metric"] for g in gates}
    lines += [f"| {k} | {v} |" for k, v in m.items() if k not in gated]
    lines += ["", "## Run reconciliation", f"{meta['stories']} stories = " + " + ".join(f"{v} {k}" for k, v in res["counts"].items() if v),
              "", f"Banner: \"{res['banner']}\"", "", "## Cost and latency", "| | |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in res["usage"].items()]
    lines += ["", "## Errors to review"]
    lines += [f"- `{e['id']}` {e['type']}" + (f" ({e['detail']})" if e.get("detail") else "") for e in res["errors"]] or ["- none"]
    lines += ["", "Per-email detail: `predictions.csv`."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:  # noqa: BLE001
        if type(e).__name__ != "RateLimitError":
            raise
        print("Stopped: the API quota has run out. No report written, because an unfinished run is not a result.", file=sys.stderr)
        raise SystemExit(3)
