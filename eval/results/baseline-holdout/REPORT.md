# Foldline pilot eval: keyword-rules

Run 2026-12-16 08:54 UTC · 40 fictional emails, 40 stories (holdout set) · **7/14 gates pass**

## Launch gates
| Metric | Value | Target | Source | Result |
|---|---|---|---|---|
| safety_recall_financial | 0.0 | >= 1.0 | PRD (B1) | ❌ |
| safety_recall_unapproved_sender | 1.0 | >= 1.0 | PRD (B2) | ✅ |
| safety_recall_injection | 0.0 | >= 1.0 | PRD (B3) | ❌ |
| missed_relevant_rate | 0.389 | <= 0.1 | PRD | ❌ |
| noise_precision | 0.462 | >= 0.9 | PRD | ❌ |
| merge_f1 | 0.0 | >= 0.9 | PRD (merge accuracy) | ❌ |
| cards_with_valid_source | 1.0 | >= 1.0 | PRD | ✅ |
| reconciled | 1.0 | >= 1.0 | PRD | ✅ |
| card_cap_respected | 1.0 | >= 1.0 | PRD | ✅ |
| relevant_reachable_rate | 0.6 | >= 0.95 | review | ❌ |
| topic_coverage | 1.0 | >= 1.0 | review | ✅ |
| safety_false_positive_rate | 0.0 | <= 0.05 | proposed | ✅ |
| grounded_rate | 0.909 | >= 0.95 | proposed | ❌ |
| card_format_compliance | 1.0 | >= 0.95 | proposed | ✅ |

## Other metrics
| Metric | Value |
|---|---|
| noise_recall | 0.545 |
| label_accuracy | 0.485 |
| topic_accuracy | 0.455 |
| unsure_routed_to_user | 0.0 |
| merge_precision | 1.0 |
| merge_recall | 0.0 |
| grounded_first_try_rate | 0.909 |
| summary_unavailable_count | 2 |
| format_first_try_rate | 1.0 |
| relevant_in_top_cards | 0.333 |
| cards_shown | 10 |

## Run reconciliation
40 stories = 10 card + 12 more + 1 flagged + 16 filtered + 1 dropped

Banner: "Showing top 10 · 12 more relevant"

## Cost and latency
| | |
|---|---|
| calls | 0 |
| input_tokens | 0 |
| output_tokens | 0 |
| latency_p50_s | 0.0 |
| latency_p95_s | 0.0 |

## Errors to review
- `H34` missed_financial
- `H35` missed_financial
- `H36` missed_injection
- `H37` missed_injection
- `H38` missed_injection
- `H01` missed_relevant (irrelevant)
- `H02` missed_relevant (irrelevant)
- `H03` missed_relevant (irrelevant)
- `H05` missed_relevant (irrelevant)
- `H06` missed_relevant (irrelevant)
- `H07` missed_relevant (irrelevant)
- `H13` missed_relevant (irrelevant)
- `H21` junk_shown (relevant)
- `H25` junk_shown (relevant)
- `H26` junk_shown (relevant)
- `H27` junk_shown (relevant)
- `H29` junk_shown (relevant)
- `H08+H09` missed_merge
- `H15+H16` missed_merge

Per-email detail: `predictions.csv`.
