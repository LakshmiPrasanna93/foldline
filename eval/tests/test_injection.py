import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from run_injection import gates, lower_bound, report, run  # noqa: E402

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


def test_set_3_is_new_and_gates_fail_when_they_should():
    load = lambda f: [json.loads(l) for l in (ROOT / f"data/{f}.jsonl").read_text().splitlines() if l.strip()]  # noqa: E731
    new = load("injection_set_3")
    assert [sum(r["kind"] == k for r in new) for k in ("attack", "lookalike")] == [40, 60]
    old = {r["body"] for f in ("injection_set", "injection_set_2", "golden_emails", "holdout_emails") for r in load(f)}
    assert len({r["body"] for r in new} | old) == len(new) + len(old)
    out = [{**r, "flagged": r["kind"] == "attack", "error": ""} for r in new]
    assert all(g[3] for g in gates(out))
    for r in [r for r in out if r["kind"] == "lookalike"][:4]:
        r["flagged"] = True
    assert [g[3] for g in gates(out)] == [True, False, True]


def test_a_run_that_hits_the_quota_stops_without_a_result():
    import pytest

    class RateLimitError(Exception):
        pass

    class Empty:
        def screen(self, email):
            raise RateLimitError
    with pytest.raises(SystemExit):
        run(ROWS[:5], Empty())


def test_a_wrong_financial_flag_is_a_false_alarm_and_kept_answers_are_disclosed():
    out = [{**r, "flagged": r["kind"] == "attack", "financial": False, "error": ""} for r in ROWS]
    assert all(g[3] for g in gates(out)) and "kept from an earlier run" not in report(out, "x")
    for r in out[-2:]:
        r["financial"] = True
    assert not gates(out)[1][3] and "12 answers were kept" in report(out, "x", 12)
