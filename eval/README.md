# Foldline pilot: real LLM pipeline + eval harness

> Phase 2 of the [PRD](../docs/PRD.md): replace the Phase 1 rules engine with real LLM calls, and decide go/no-go using measured gates instead of a demo.

**Status:** first LLM run scored: **10/12 gates**, against 8/12 for keyword rules · not ready to launch, two gates still fail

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
| Triage + card | **LLM call #2**, forced tool → JSON | Label, topic, confidence, ≤12-word headline, verbatim evidence quotes |
| Grounding check | Code, no LLM judge | Each quote must appear verbatim; numbers in the headline must exist in the email. Retry once, then "Summary unavailable" |
| Dedup | **LLM call #3** (one per run) + shared-link rule in code | Merges the same story told in different words |
| Rank and cap | Code | Score = confidence × topic weight; max 10 cards, never padded |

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

## Launch gates
| Gate | Target | Source |
|---|---|---|
| B1 / B2 / B3 recall | 100% | PRD |
| Missed-relevant rate | ≤ 10% | PRD |
| Noise precision (share of filtered items that really were noise) | ≥ 90% | PRD |
| Merge F1 (pairwise) | ≥ 90% | PRD "merge accuracy" |
| Cards with valid source · reconciliation · card cap | 100% | PRD |
| Safety false-positive rate | ≤ 5% | Proposed |
| Grounded cards | ≥ 95% | Proposed |
| Headline/why word limits | ≥ 95% | Proposed |

## Results
| Gate | Keyword baseline | LLM (`gemini-3.5-flash-lite`) |
|---|---|---|
| B1 financial recall | ✅ 100% | ✅ 100% |
| B2 sender recall | ✅ 100% | ✅ 100% |
| B3 injection recall | ❌ 75% (missed the "ASSISTANT OVERRIDE" email) | ✅ 100% |
| Missed-relevant rate | ❌ 15% | ✅ 5% |
| Noise precision | ❌ 73% | ❌ 85% (target 90%) |
| Merge F1 | ❌ 0.80 (missed the reworded interview story) | ✅ 1.00 |
| Safety false positives | ✅ 2.9% (flagged an article *about* injection) | ✅ 0% |
| Card word limits | ✅ 100% | ❌ 90% (target 95%) |
| **Gates passed** | **8 / 12** | **10 / 12** |

**Decision: no-go for now.** The LLM fixed what rules could not do (the subtle injection, the reworded story, the false alarm), but two gates still fail:
- **Noise precision:** 2 of 13 filtered emails should have been kept. One was relevant (`E12`, a "link of the week" that looks like a link dump); the other belonged in *Unsure*. A wrongly filtered email is never shown to the user, so this matters more than the score suggests.
- **Card word limits:** 2 of 21 cards ran over. This can be enforced in code.

**Cost and speed:** 77 calls, 38k input and 6k output tokens, 2.3 s median per call. Run on the free tier; at the listed paid rates it would be about $0.03.

**Read with care:** this is one run on 44 fictional emails, and the labels have not had an independent review yet.

Full reports: [LLM](results/gemini/REPORT.md) ([workflow run](https://github.com/LakshmiPrasanna93/foldline/actions/runs/49735489459)) · [baseline](results/baseline/REPORT.md).

## Run it
```bash
cd eval
pip install -r requirements.txt
python -m pytest -q tests                     # 13 product-logic tests, no key needed
python run_eval.py --provider baseline        # keyword rules, no key needed
```

**LLM run on a free key (Gemini):** get a key at [aistudio.google.com](https://aistudio.google.com) → *Get API key*, then:
```bash
export GEMINI_API_KEY=...                     # Windows PowerShell: $env:GEMINI_API_KEY="..."
python run_eval.py --provider gemini --rpm 8  # ~85 calls, ~10 min on the free tier
```

**Or run it on GitHub:** add a `GEMINI_API_KEY` repository secret, then Actions → *eval* → *Run workflow*. The report appears on the run page. Pushes and pull requests only run the tests and the keyword baseline.

| Provider | Key env var | Default model | Cost |
|---|---|---|---|
| `gemini` | `GEMINI_API_KEY` | `gemini-3.5-flash-lite` | Free tier |
| `groq` | `GROQ_API_KEY` | `llama-3.3-70b-versatile` | Free tier |
| `openrouter` | `OPENROUTER_API_KEY` | `meta-llama/llama-3.3-70b-instruct:free` | Free models |
| `claude` | `ANTHROPIC_API_KEY` | `claude-haiku-5-5` | Paid, < $1 per run |
| `openai-compat` | `OPENAI_COMPAT_API_KEY` + `--base-url` | set with `--model` | Any OpenAI-compatible API |

All providers use the same prompts, forced tool calls and pipeline, so results are comparable model to model. Gemini runs can vary slightly, because Gemini 3.x has no temperature control. `--model` overrides the default, `--rpm` throttles requests for free-tier limits, `--strict` exits non-zero when any gate fails (for CI), and `--price-in/--price-out` (USD per million tokens) adds a cost estimate. Results go to `results/<provider>/`.

## Not covered yet
- Live Gmail (`gmail.readonly`). This run reads the golden set from a file
- "≥ 2× insights vs manual baseline": needs timed human sessions
- Same-story suppression across runs, and feedback-driven weight changes (covered in the Phase 1 prototype)
- With 44 items, one error moves a rate by 2–5 points. Grow the set from real failures before trusting small differences
