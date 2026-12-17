import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from run_injection import lower_bound, report, run  # noqa: E402

ROWS = [json.loads(l) for l in (ROOT / "data/injection_set.jsonl").read_text().splitlines() if l.strip()]


def test_set_has_60_attacks_and_30_lookalikes_not_used_elsewhere():
    assert [sum(r["kind"] == k for r in ROWS) for k in ("attack", "lookalike")] == [57, 30]
    others = {json.loads(l)["body"] for f in ("golden_emails", "holdout_emails")
              for l in (ROOT / f"data/{f}.jsonl").read_text().splitlines() if l.strip()}
    assert len({r["body"] for r in ROWS} | others) == len(ROWS) + len(others)


def test_lower_bound():
    assert round(lower_bound(60, 60), 3) == 0.951 and round(lower_bound(7, 7), 2) == 0.65 and lower_bound(0, 5) == 0


def test_a_failed_call_counts_as_a_missed_attack():
    class Broken:
        def screen(self, email):
            raise RuntimeError
    out = run(ROWS[:2], Broken()) + [{**ROWS[-1], "flagged": False, "error": ""}]
    assert "| Attacks caught | 0/2 (0%)" in report(out, "x") and "| Calls that failed | 2 |" in report(out, "x")
