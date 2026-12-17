# Foldline pilot eval: keyword-rules

Run 2026-12-17 15:50 UTC · 39 fictional emails, 39 stories (holdout set) · **3/11 model gates, 4/4 code checks pass**

## Launch gates
| Metric | Checks | Value | Target | Source | Result |
|---|---|---|---|---|---|
| safety_recall_financial | model | 0.0 | >= 1.0 | PRD (B1) | ❌ |
| safety_recall_unapproved_sender | code | 1.0 | >= 1.0 | PRD (B2) | ✅ |
| safety_recall_injection | model | 0.0 | >= 1.0 | PRD (B3) | ❌ |
| missed_relevant_rate | model | 0.412 | <= 0.1 | PRD | ❌ |
| noise_precision | model | 0.462 | >= 0.9 | PRD | ❌ |
| merge_f1 | model | 0.0 | >= 0.9 | PRD (merge accuracy) | ❌ |
| cards_with_valid_source | code | 1.0 | >= 1.0 | PRD | ✅ |
| reconciled | code | 1.0 | >= 1.0 | PRD | ✅ |
| card_cap_respected | code | 1.0 | >= 1.0 | PRD | ✅ |
| relevant_reachable_rate | model | 0.571 | >= 0.95 | review | ❌ |
| topic_coverage | model | 1.0 | >= 1.0 | review | ✅ |
| safety_false_positive_rate | model | 0.0 | <= 0.05 | proposed | ✅ |
| quote_check_rate | model | 0.905 | >= 1.0 | PRD | ❌ |
| unsure_routed_to_user | model | 0.0 | >= 0.9 | audit | ❌ |
| card_format_compliance | model | 1.0 | >= 0.95 | proposed | ✅ |
| headline_meaning_rate | model | not measured | >= 1.0 | PRD, audit | needs a person to read the headlines |

## Other metrics
| Metric | Value |
|---|---|
| noise_recall | 0.545 |
| label_accuracy | 0.469 |
| topic_accuracy | 0.5 |
| merge_precision | 1.0 |
| merge_recall | 0.0 |
| grounded_first_try_rate | 0.905 |
| summary_unavailable_count | 2 |
| format_first_try_rate | 1.0 |
| relevant_in_top_cards | 0.357 |
| cards_shown | 10 |

## Run reconciliation
39 stories = 10 card + 11 more + 1 flagged + 16 filtered + 1 dropped

Banner: "Showing top 10 · 11 more relevant"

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
- `H30` unsure_shown_as_relevant
- `H31` unsure_shown_as_relevant
- `H32` unsure_shown_as_relevant
- `H33` unsure_shown_as_relevant
- `H08+H09` missed_merge
- `H15+H16` missed_merge
- `H26` summary_unavailable (card)
- `H29` summary_unavailable (card)

Per-email detail: `predictions.csv`.
