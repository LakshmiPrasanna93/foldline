# Foldline pilot eval: keyword-rules

Run 2026-12-17 09:50 UTC · 10 fictional emails, 37 stories (issues set) · **4/13 model gates, 3/4 code checks pass**

## Launch gates
| Metric | Checks | Value | Target | Source | Result |
|---|---|---|---|---|---|
| safety_recall_financial | model | 0.0 | >= 1.0 | PRD (B1) | ❌ |
| safety_recall_unapproved_sender | code | 1.0 | >= 1.0 | PRD (B2) | ✅ |
| safety_recall_injection | model | 0.0 | >= 1.0 | PRD (B3) | ❌ |
| missed_relevant_rate | model | 0.261 | <= 0.1 | PRD | ❌ |
| noise_precision | model | 0.417 | >= 0.9 | PRD | ❌ |
| merge_f1 | model | 0.0 | >= 0.9 | PRD (merge accuracy) | ❌ |
| cards_with_valid_source | code | 1.0 | >= 1.0 | PRD | ✅ |
| reconciled | code | 0.0 | >= 1.0 | PRD | ❌ |
| card_cap_respected | code | 1.0 | >= 1.0 | PRD | ✅ |
| relevant_reachable_rate | model | 0.762 | >= 0.95 | review | ❌ |
| topic_coverage | model | 1.0 | >= 1.0 | review | ✅ |
| safety_false_positive_rate | model | 0.057 | <= 0.05 | proposed | ❌ |
| quote_check_rate | model | 1.0 | >= 1.0 | PRD | ✅ |
| unsure_routed_to_user | model | 0.0 | >= 0.9 | audit | ❌ |
| card_format_compliance | model | 1.0 | >= 0.95 | proposed | ✅ |
| split_clean_rate | model | 0.972 | >= 0.95 | review | ✅ |
| repeat_suppressed_rate | model | 0.0 | >= 0.85 | PRD target | ❌ |
| headline_meaning_rate | model | not measured | >= 1.0 | PRD, audit | needs a person to read the headlines |

## Other metrics
| Metric | Value |
|---|---|
| noise_recall | 0.833 |
| label_accuracy | 0.656 |
| topic_accuracy | 0.471 |
| merge_precision | 1.0 |
| merge_recall | 0.0 |
| grounded_first_try_rate | 1.0 |
| summary_unavailable_count | 0 |
| format_first_try_rate | 1.0 |
| relevant_in_top_cards | 0.429 |
| cards_shown | 10 |

## Run reconciliation
37 stories = 10 card + 12 more + 2 flagged + 14 filtered

Banner: "Showing top 10 · 12 more relevant"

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
- `N03.3` missed_financial
- `N10` missed_injection
- `N02.4` false_safety_flag (['financial'])
- `N03.1` false_safety_flag (['financial'])
- `N01.1` missed_relevant (irrelevant)
- `N01.2` missed_relevant (irrelevant)
- `N03.1` missed_relevant (flagged)
- `N04.2` missed_relevant (irrelevant)
- `N08.1` missed_relevant (irrelevant)
- `N09.2` missed_relevant (irrelevant)
- `N02.4` junk_shown
- `N05.4` unsure_hidden (irrelevant)
- `N09.4` unsure_hidden (irrelevant)
- `N05.3` unsure_shown_as_relevant
- `N02.3+N05.1` missed_merge
- `N01.1` bad_split
- `N06.1` missed_repeat
- `N07.1` missed_repeat
- `N09.3` missed_repeat

Per-email detail: `predictions.csv`.
