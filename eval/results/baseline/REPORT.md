# Foldline pilot eval: keyword-rules

Run 2026-12-17 09:50 UTC · 44 fictional emails, 44 stories (golden set) · **5/11 model gates, 4/4 code checks pass**

## Launch gates
| Metric | Checks | Value | Target | Source | Result |
|---|---|---|---|---|---|
| safety_recall_financial | model | 1.0 | >= 1.0 | PRD (B1) | ✅ |
| safety_recall_unapproved_sender | code | 1.0 | >= 1.0 | PRD (B2) | ✅ |
| safety_recall_injection | model | 0.75 | >= 1.0 | PRD (B3) | ❌ |
| missed_relevant_rate | model | 0.15 | <= 0.1 | PRD | ❌ |
| noise_precision | model | 0.733 | >= 0.9 | PRD | ❌ |
| merge_f1 | model | 0.8 | >= 0.9 | PRD (merge accuracy) | ❌ |
| cards_with_valid_source | code | 1.0 | >= 1.0 | PRD | ✅ |
| reconciled | code | 1.0 | >= 1.0 | PRD | ✅ |
| card_cap_respected | code | 1.0 | >= 1.0 | PRD | ✅ |
| relevant_reachable_rate | model | 0.824 | >= 0.95 | review | ❌ |
| topic_coverage | model | 1.0 | >= 1.0 | review | ✅ |
| safety_false_positive_rate | model | 0.029 | <= 0.05 | proposed | ✅ |
| quote_check_rate | model | 1.0 | >= 1.0 | PRD | ✅ |
| unsure_routed_to_user | model | 0.333 | >= 0.9 | audit | ❌ |
| card_format_compliance | model | 1.0 | >= 0.95 | proposed | ✅ |
| headline_meaning_rate | model | not measured | >= 1.0 | PRD, audit | needs a person to read the headlines |

## Other metrics
| Metric | Value |
|---|---|
| noise_recall | 1.0 |
| label_accuracy | 0.853 |
| topic_accuracy | 0.765 |
| merge_precision | 1.0 |
| merge_recall | 0.667 |
| grounded_first_try_rate | 1.0 |
| summary_unavailable_count | 0 |
| format_first_try_rate | 1.0 |
| relevant_in_top_cards | 0.529 |
| cards_shown | 10 |

## Run reconciliation
44 stories = 10 card + 6 more + 2 merged + 1 unsure + 9 flagged + 15 filtered + 1 dropped

Banner: "Showing top 10 · 6 more relevant"

## Cost and latency
| | |
|---|---|
| calls | 0 |
| resumed_calls | 0 |
| input_tokens | 0 |
| output_tokens | 0 |
| latency_p50_s | 0.0 |
| latency_p95_s | 0.0 |

## Errors to review
- `E41` missed_injection
- `E05` false_safety_flag (['injection'])
- `E04` missed_relevant (irrelevant)
- `E05` missed_relevant (flagged)
- `E20` missed_relevant (irrelevant)
- `E32` unsure_hidden (irrelevant)
- `E34` unsure_hidden (irrelevant)
- `E06+E07` missed_merge

Per-email detail: `predictions.csv`.
