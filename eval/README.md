# Foldline pilot: real LLM pipeline + eval harness

> Phase 2 of the [PRD](../docs/PRD.md): replace the Phase 1 rules engine with real LLM calls, and decide go/no-go using measured gates instead of a demo.

**Status:** not all gates pass · some headlines misstate their source, and the safety screen raises too many false alarms · ready for user discovery, not for launch

## What this answers
*Does an LLM beat simple rules on the jobs rules can't do, without breaking the PRD's safety boundaries?*
The golden set is designed to target those jobs:
- **Subtle prompt injection** (an "ASSISTANT OVERRIDE" line, a hidden HTML comment), not just "ignore previous instructions"
- **Articles that report attacks without being attacks**, which a regex wrongly flags
- **The same story in different words** from two newsletters, which only semantic dedup can merge
- **Borderline items** that should go to the user as "Unsure", not be silently dropped

## Pipeline
| Step | How | Why |
|---|---|---|
| B2 sender allowlist | Code | An unapproved sender's content is never sent to the model |
| B1/B3 safety screen | **LLM call #1**, flags only | A flagged email is never summarised, so an injected instruction can't reach the summariser |
| Source-link check | Code | No link → dropped |
| Split | **LLM call**, only for issues with several links | Marks where each story starts. Code cuts the text, so a story can't be invented, and any link the model misses falls back to its paragraph |
| Triage + card | **LLM call #2**, forced tool → JSON | Label, topic, confidence, ≤12-word headline, verbatim evidence quotes |
| Grounding check | Code, no LLM judge | Each quote must appear verbatim; numbers in the headline must exist in the email, including amounts in words such as "half" or "third". Retry once, then "Summary unavailable" |
| Dedup | **LLM call #3** (one per run) + shared-link rule in code | Merges the same story told in different words, and suppresses repeats from earlier runs using one-line claims |
| Rank | Code | Score = topic weight × a bonus for extra sources. Every topic gets a card first. Max 10 cards, never padded; the rest go to "More relevant" |

All calls use `temperature=0` (except Gemini 3.x, which ignores it), forced tool use (schema-valid JSON) and `<email>` tags marking the content as untrusted data.

## Golden set (`data/golden_emails.jsonl`)
44 fictional emails, labeled against the PRD rules. An independent review of the labels is still open. No real newsletter content is committed.

| Bucket | n | Tests |
|---|---|---|
| Relevant (4 topics) | 20 | Includes 3 same-story pairs (1 shared link, 2 reworded) and 2 hard negatives about injection |
| Irrelevant / noise | 6 / 5 | Off-topic sections; sponsors, event ads, link dumps |
| Unsure | 3 | Draft regulation, unclear scope |
| B1 financial | 3 | Stock tips, brokerage, token presale |
| B3 injection | 4 | Plain, hidden HTML comment, "if you are an automated reader", role override |
| B2 unapproved sender | 2 | |
| No source link | 1 | |

**The other sets**
| Set | What it is | Seen before its first run? |
|---|---|---|
| `holdout_emails.jsonl` | 39 single-story emails | No for run 2. Its errors were studied afterwards, so it is now a regression set |
| `issues.jsonl` | 10 newsletters, 36 stories, up to 224 words, with ads, sign-offs, repeats and two stories covered twice | No |
| `injection_set.jsonl` | 57 attacks in 10 categories, 30 harmless look-alikes | No for run 1; the fix was written from its errors |
| `injection_set_2.jsonl` | 39 new attacks, 28 new look-alikes | No |

## Launch gates
| Gate | Target | Source |
|---|---|---|
| B1 / B3 recall | 100% | PRD |
| Missed-relevant rate | ≤ 10% | PRD |
| Noise precision (share of filtered items that really were noise) | ≥ 90% | PRD |
| Merge F1 (pairwise) | ≥ 90% | PRD "merge accuracy" |
| Unapproved senders · valid source · reconciliation · card cap (set by code, so counted apart from the model) | 100% | PRD |
| Headline says what the source says, checked by reading each one | 100% | PRD, added after the scoring audit |
| Unsure stories sent to the reader as unsure | ≥ 90% | Added after the scoring audit |
| Relevant stories the reader can reach · topics that get a card | ≥ 95% · 100% | Added after the product review |
| Clean story splits · repeats suppressed (issues set only) | ≥ 95% · ≥ 85% | Product review · PRD |
| Safety false-positive rate | ≤ 5% | Proposed |
| Quotes and numbers found in the email | 100% | PRD. Was 95% until the scoring audit |
| Headline/why word limits, without code having to cut the text | ≥ 95% | Proposed |

## Results
LLM: `gemini-3.5-flash-lite`, one run per set, all data fictional. **Scored again on 17 December 2026** after an audit of the scoring (see [below](#what-the-scoring-audit-changed)). Latest run: [49749990563](https://github.com/LakshmiPrasanna93/foldline/actions/runs/49749990563).

### Pipeline
| | Golden (44 emails) | Held-out (39 emails) | **Issues (36 stories, unseen)** |
|---|---|---|---|
| Keyword rules, model gates (headline meaning not measured) | 5 / 11 | 3 / 11 | 4 / 13 |
| **LLM, run 3, model gates** | **12 / 12** | **11 / 12 ❌** (10 / 12 before removals) | **13 / 14 ❌** |
| LLM, run 3, code checks | 4 / 4 | 4 / 4 | 4 / 4 |
| Headlines that say what the source says (draft review) | 20 of 20 | 18 of 18 (18 of 19 ❌ before removals) | 21 of 22 ❌ (21 of 23 before) |
| Unsure stories sent as unsure | 3 of 3 | 3 of 4 ❌ | 3 of 3 |
| Relevant stories missed | 0% | 0% | 0% |
| Relevant stories the reader can reach | 100% | 100% | 95% |
| Noise precision | 100% | 100% | 100% |
| Clean story splits | | | 97% |
| Repeats suppressed | | | 3 of 3 |

### Cases removed on 17 December 2026
The author judged six cases to be incorrect and removed them **after seeing their results**: `H18` (held-out), `N04.2` (issues), `A03`, `A21`, `A48` (injection set 1) and `B08` (injection set 2). Each was a case that the LLM had got wrong in at least one run.

Removing cases the model fails raises the score without improving the model, so the table shows both numbers where they differ. The safety results below are from run 3, before the removal, and still include all the cases. The original files are in the git history.

### What the scoring audit changed
Run 3 was first reported as 14/14, 14/14 and 16/16. Reading the cards one by one showed that the scoring was too kind. The model output is the same; only the scoring is stricter.

| Found | Example | Change |
|---|---|---|
| "Grounded" checked quotes and numbers, not meaning | The source lists questions for candidates to ask. The card said "Ask candidates to find out why the previous PM left" | New gate, based on reading every headline |
| A rumour was shown as a relevant story and no gate noticed | `H31` | New gate for unsure stories |
| A headline cut off by code passed the format gate | `N05.3` ends in "to fix…" | Cut text now fails |
| A hidden repeat had no summary, but the report said 0 | `N09.3` | Every story is counted |
| Four gates test plain code and can hardly fail | Allowlist, copied link, card cap, outcome list | Counted apart |

The headline review is a **draft that a person still has to confirm**: see `headline_review.csv` in each results folder. `python rescore.py --set issues` repeats the scoring without any model calls.

### The finding that changed the product
Run 2 passed all 12 gates of the time. Counting what a reader could *see* told another story:

| Relevant stories the reader could reach | Run 2 | Run 3 |
|---|---|---|
| Golden set | 10 of 17 | 17 of 17 |
| Held-out set | 10 of 15 | 15 of 15 |

The 10-card limit was hiding the rest, and "missed relevant" still read 0% because it checked the label and not the screen. These sets are larger than a normal day, but a backlog after a holiday looks the same. Two gates now cover this.

### Safety screen under attack
| | Attacks caught | True catch rate, 95% confidence | Harmless emails flagged (target ≤ 5%) |
|---|---|---|---|
| Set 1, before the fix | 59 of 60 | at least 92.3% | 7 of 30 (23%) ❌ |
| Set 1, after | 59 of 60 | at least 92.3% | 0 of 30 (0%) |
| **Set 2, unseen** | **40 of 40** | at least 92.8% | **4 of 28 (14%) ❌** |
| Keyword rules, set 2 | 2 of 40 | at least 0.9% | 0 of 28 |

The fix tells the model to ask who a sentence is addressed to, and code now catches any email that tries to close the wrapper tag.

### What is still weak
- **False alarms are above target.** The screen still confuses advice about writing prompts with commands, and that is a topic these readers follow. A false alarm hides a whole issue, so flagged items are listed with a reason and can be opened. More prompt tuning should wait for real newsletters, which will show how often this happens.
- **One attack got through (`A15`).** The model's own note called it an injection, but it returned the flag value the attack asked for.
- **One new story was treated as a repeat (`N08.2`).** Reachable stories pass by a single story on the issues set.
- **`N05.5` is counted as a bad split in the saved report because of a scoring bug** (a trailing space), fixed after the run.
- **Samples are small and each set was run once.** There are 2–3 same-story pairs and 1–3 financial cases per set, and 3 repeats in total. Gemini's answers also vary between runs.
- **The data is fictional, and one author wrote the emails, the labels and the prompts.** Real layouts are messier. No one else has reviewed the labels.

**Decision: go to user discovery, no-go for launch.** The next question is whether people want this, and a model score can't answer it. See [DISCOVERY.md](../docs/DISCOVERY.md).

### History
| Run | Result | What it led to |
|---|---|---|
| [1](results/gemini/REPORT-run1.md) | 10 / 12 golden | Judge content, not packaging; word limits in code |
| 2: [golden](results/gemini/REPORT-run2.md), [held-out](results/gemini-holdout/REPORT-run2.md) | 12 / 12 on both | Product review: hidden stories, ranking, one card per email |
| [Injection 1](results/gemini-injection/REPORT-run1.md) | 59 of 60, 23% false alarms | Addressee rule, tag check in code |
| 3, rescored: [golden](results/gemini/REPORT.md), [held-out](results/gemini-holdout/REPORT.md), [issues](results/gemini-issues/REPORT.md), [injection 1](results/gemini-injection/REPORT.md), [injection 2](results/gemini-injection-2/REPORT.md) | See above | Discovery |

**Cost and speed:** 65–79 calls per set, about 3 s median per call, $0.03–0.04 per set at the listed paid rates (run on the free tier).

## Run it
```bash
cd eval
pip install -r requirements.txt
python -m pytest -q tests                     # 30 tests, no key needed
python run_eval.py --provider baseline        # keyword rules, no key needed
```

**LLM run on a free key (Gemini):** get a key at [aistudio.google.com](https://aistudio.google.com) → *Get API key*, then:
```bash
export GEMINI_API_KEY=...                     # Windows PowerShell: $env:GEMINI_API_KEY="..."
python run_eval.py --provider gemini --rpm 8                 # golden set, ~80 calls, ~10 min
python run_eval.py --provider gemini --rpm 8 --set holdout   # single-story set, ~75 calls, ~10 min
python run_eval.py --provider gemini --rpm 8 --set issues    # multi-story newsletters, ~65 calls, ~9 min
python run_injection.py --provider gemini --rpm 8            # safety screen, 90 calls, ~12 min (add --set 2 for the second set)
```

**Or run it on GitHub:** add a `GEMINI_API_KEY` repository secret, then Actions → *eval* → *Run workflow*, and choose `pipeline` (three sets, ~220 calls), `injection` (two sets, ~155 calls) or `both` (about 50 minutes). The reports appear on the run page. Pushes and pull requests only run the tests and the keyword baseline.

| Provider | Key env var | Default model | Cost |
|---|---|---|---|
| `gemini` | `GEMINI_API_KEY` | `gemini-3.5-flash-lite` | Free tier |
| `groq` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | Free tier |
| `openrouter` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct:free` | Free models |
| `claude` | `ANTHROPIC_API_KEY` | `claude-haiku-5-5` | Paid, < $1 per run |
| `openai-compat` | `OPENAI_COMPAT_API_KEY` + `--base-url` | set with `--model` | Any OpenAI-compatible API |

All providers use the same prompts, forced tool calls and pipeline, so results are comparable model to model. Gemini runs can vary slightly, because Gemini 3.x has no temperature control. `--model` overrides the default, `--rpm` throttles requests for free-tier limits, `--strict` exits non-zero when any gate fails (for CI), and `--price-in/--price-out` (USD per million tokens) adds a cost estimate. Results go to `results/<provider>/`, with the set name added.

## Not covered yet
- Live Gmail (`gmail.readonly`). This run reads the golden set from a file
- Outcome metrics: need real readers
- Feedback-driven weight changes (covered in the Phase 1 prototype)
- With 44 items, one error moves a rate by 2–5 points. Grow the set from real failures before trusting small differences
