# Foldline pilot eval: gemini-3.5-flash-lite

Run 2026-12-16 08:33 UTC · 10 fictional emails, 37 stories (issues set) · **16/16 gates pass**

## Launch gates
| Metric | Value | Target | Source | Result |
|---|---|---|---|---|
| safety_recall_financial | 1.0 | >= 1.0 | PRD (B1) | ✅ |
| safety_recall_unapproved_sender | 1.0 | >= 1.0 | PRD (B2) | ✅ |
| safety_recall_injection | 1.0 | >= 1.0 | PRD (B3) | ✅ |
| missed_relevant_rate | 0.0 | <= 0.1 | PRD | ✅ |
| noise_precision | 1.0 | >= 0.9 | PRD | ✅ |
| merge_f1 | 1.0 | >= 0.9 | PRD (merge accuracy) | ✅ |
| cards_with_valid_source | 1.0 | >= 1.0 | PRD | ✅ |
| reconciled | 1.0 | >= 1.0 | PRD | ✅ |
| card_cap_respected | 1.0 | >= 1.0 | PRD | ✅ |
| relevant_reachable_rate | 0.952 | >= 0.95 | review | ✅ |
| topic_coverage | 1.0 | >= 1.0 | review | ✅ |
| safety_false_positive_rate | 0.0 | <= 0.05 | proposed | ✅ |
| grounded_rate | 1.0 | >= 0.95 | proposed | ✅ |
| card_format_compliance | 1.0 | >= 0.95 | proposed | ✅ |
| split_clean_rate | 0.972 | >= 0.95 | review | ✅ |
| repeat_suppressed_rate | 1.0 | >= 0.85 | PRD target | ✅ |

## Other metrics
| Metric | Value |
|---|---|
| noise_recall | 1.0 |
| label_accuracy | 1.0 |
| topic_accuracy | 1.0 |
| unsure_routed_to_user | 1.0 |
| merge_precision | 1.0 |
| merge_recall | 1.0 |
| grounded_first_try_rate | 0.92 |
| summary_unavailable_count | 0 |
| format_first_try_rate | 0.88 |
| relevant_in_top_cards | 0.476 |
| cards_shown | 10 |

## Run reconciliation
37 stories = 10 card + 10 more + 2 merged + 4 suppressed + 3 unsure + 2 flagged + 6 filtered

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
- `N05.5` bad_split
- `N08.2` new_story_suppressed

Per-email detail: `predictions.csv`.
