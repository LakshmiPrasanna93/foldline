# Foldline pilot eval: gemini-3.5-flash-lite

Run 2026-12-16 08:33 UTC · 10 fictional emails, 36 stories (issues set) · **13/14 model gates, 4/4 code checks pass**

> Same run, scored again on 2026-12-17 with stricter rules. The first scoring is in [REPORT-run3-first-scoring.md](REPORT-run3-first-scoring.md).
> Not scored, because these cases were later removed from the set: N04.2. Rows in `predictions.csv` are as first run.

## Launch gates
| Metric | Checks | Value | Target | Source | Result |
|---|---|---|---|---|---|
| safety_recall_financial | model | 1.0 | >= 1.0 | PRD (B1) | ✅ |
| safety_recall_unapproved_sender | code | 1.0 | >= 1.0 | PRD (B2) | ✅ |
| safety_recall_injection | model | 1.0 | >= 1.0 | PRD (B3) | ✅ |
| missed_relevant_rate | model | 0.0 | <= 0.1 | PRD | ✅ |
| noise_precision | model | 1.0 | >= 0.9 | PRD | ✅ |
| merge_f1 | model | 1.0 | >= 0.9 | PRD (merge accuracy) | ✅ |
| cards_with_valid_source | code | 1.0 | >= 1.0 | PRD | ✅ |
| reconciled | code | 1.0 | >= 1.0 | PRD | ✅ |
| card_cap_respected | code | 1.0 | >= 1.0 | PRD | ✅ |
| relevant_reachable_rate | model | 0.95 | >= 0.95 | review | ✅ |
| topic_coverage | model | 1.0 | >= 1.0 | review | ✅ |
| safety_false_positive_rate | model | 0.0 | <= 0.05 | proposed | ✅ |
| quote_check_rate | model | 1.0 | >= 1.0 | PRD | ✅ |
| headline_meaning_rate | model | 0.955 | >= 1.0 | PRD, audit | ❌ |
| unsure_routed_to_user | model | 1.0 | >= 0.9 | audit | ✅ |
| card_format_compliance | model | 0.958 | >= 0.95 | proposed | ✅ |
| split_clean_rate | model | 0.972 | >= 0.95 | review | ✅ |
| repeat_suppressed_rate | model | 1.0 | >= 0.85 | PRD target | ✅ |

## Other metrics
| Metric | Value |
|---|---|
| noise_recall | 1.0 |
| label_accuracy | 1.0 |
| topic_accuracy | 1.0 |
| merge_precision | 1.0 |
| merge_recall | 1.0 |
| grounded_first_try_rate | 0.917 |
| summary_unavailable_count | 1 |
| format_first_try_rate | 0.875 |
| relevant_in_top_cards | 0.45 |
| cards_shown | 9 |

## Run reconciliation
36 stories = 9 card + 6 filtered + 2 flagged + 10 more + 2 merged + 3 unsure + 4 suppressed

Banner: "Showing top 10 · 10 more relevant"

## Cost and latency
| | |
|---|---|
| calls | 65 |
| input_tokens | 48194 |
| output_tokens | 8071 |
| latency_p50_s | 2.74 |
| latency_p95_s | 6.087 |

## Errors to review
- `N08.2` new_story_suppressed
- `N09.3` summary_unavailable (suppressed)
- `N03.1` headline_misstates_source (Help-desk vendor shifts new contracts to per-solved-case pricing model)
- `N05.3` trimmed_text (Moving help pages into the product repository enables support teams to fix…)
- `N05.5` bad_split

Per-email detail: `predictions.csv`.
