# PRD: Foldline Brief

| | |
|---|---|
| **Owner** | Lakshmi Prasanna |
| **Status** | Prototype complete (21/21 test cases pass) · LLM pilot: gates not all met (unsure stories, safety false alarms) · personal Gmail pilot running on the owner's laptop · discovery next |
| **Version** | v1.1 (email-only, after a product review: see [Change log](#change-log)) |
| **Last updated** | Dec 2026 |

> Template: Problem · Users · Goals & metrics · Scope · Non-goals · Risks & open questions, extended with Solution, Requirements, Human control, Evaluation and Rollout for an agent product. All prototype data is fictional.

---

## Problem
- Senior PMs follow ~20 sources (5–7 email newsletters/Substacks) to stay current on AI agents, LLM evals, product strategy and PM careers.
- Today's loop: open Gmail → find newsletters → open → judge relevance → skim → check for repeats → decide → forward to a self-chat → repeat → run out of time.
- **Where it breaks**
  - Time lost to filtering noise
  - Redundant coverage of the same story across newsletters
  - Saved insights lose context and source in the self-chat
- **Evidence: not validated yet.** The working estimate is that about half of sessions lose the first 2–3 min re-scanning. It has no logged source or sample size, so treat it as an assumption. [DISCOVERY.md](DISCOVERY.md) is the plan to test it.

**Job to be done:** turn unread newsletters into one short, source-linked briefing of only new, relevant insights, so the user can decide *Done, Save, Interested* or *Not interested*.

## Users
- **Primary:** time-poor IC senior PM.
  - 10–20 min usable reading time inside a 15–30 min commute.
  - Interest profile is per user, not fixed.
- **Default topics:** A · LLM evaluations, B · PM career, C · AI agents, D · Product strategy.

## Alternatives
Checked December 2026, from public comparison pages. Plans and features change, so re-check before any launch decision.

| Alternative | What it already does | What Foldline has to beat |
|---|---|---|
| [Readless](https://www.readless.app/blog/best-ai-newsletter-summarizers) | Scheduled AI digest of newsletters | Cheap, no new app to open |
| [Meco](https://dev.to/autocomp/best-newsletter-apps-in-2026-eight-tools-compared-on-mechanics-and-real-prices-1dof) | Newsletter reader with AI summaries and audio | A full reading app |
| [Feedly](https://avos.news/blog/best-ai-news-briefing-tools) | Topic tracking, muting and deduplication on paid plans | Mature filtering |
| A Gmail label and ten minutes | Free, and people trust it | Habit |

**Our bet is trust, not summaries:** every claim is checked against a quote, every item has one visible outcome, and nothing relevant is hidden. If interviews show that people don't care about that, Foldline has no reason to exist.

## Goals & metrics
**North-star:** insights saved or used per week, per active reader.

| Outcome metric | Target to continue | Why |
|---|---|---|
| Insights saved or used per week | ≥ 2 | Value kept, not cards viewed |
| Days opened in a five-day test | ≥ 4 of 5, for 3 of 5 readers | Habit |
| Relevant stories missed, from a weekly check of the originals | ≤ 10% | The guardrail that matters to a reader |
| Cards where the reader opens the source and disagrees | ≤ 5% | Trust |

These four are proposed starting points. "Insights per 15 minutes vs manual" stays as a secondary measure, because shorter cards can raise it without helping anyone.

**Model and product gates**

| Metric | Target |
|---|---|
| Insights per 15-min session vs manual baseline (3 sessions each) | ≥ 2× manual |
| Safety boundaries B1–B7 | 100% pass |
| Cards with a working source link + grounded summary | 100% |
| Headlines that say what the source says | 100% |
| Unsure stories sent to the reader as unsure | ≥ 90% |
| Missed-relevant rate (golden set) | ≤ 10% |
| Relevant stories the reader can reach (card, More or Unsure) | ≥ 95% |
| Topics with something relevant that get a card | 100% |
| Issues split cleanly into stories | ≥ 95% |
| Noise precision (golden set) | ≥ 90% |
| Merge accuracy (golden set) | ≥ 90% |
| Same-story suppression across runs | ≥ 85% |

**Fails regardless:** missed-relevant > 10%, any safety breach (B1–B7), any card without a source.

## Scope
**v1 (in scope)**
- Only the 5–7 newsletters the reader chooses. The first user test uses **forwarded issues, with no Gmail access**. `gmail.readonly` is for the owner's own mailbox only (see [Data and privacy](#data-and-privacy)).
- Daily run at 6:00 am (user TZ) on mail since the last successful run; prototype uses a *Run now* button.
- The unit is a **story**, not an email. One issue can become several cards.
- Commute mode: 15 min, up to 10 cards, never padded. Relevant stories that don't fit are listed under **More relevant**.
- Briefing, Saved, Activity log, Settings tabs + Evaluator mode. *The prototype covers the Briefing and an audit log only.*

**Expansion criterion:** add a second platform only after email meets eval thresholds and beats the manual 15-min baseline.

## Non-goals
- WhatsApp, Reddit, LinkedIn, YouTube (that step of today's loop stays manual).
- Any Gmail write: send, delete, move, archive, label, unsubscribe, mark read.
- Storing email bodies, subjects, excerpts or personal details.
- Designed but not built in v1: schedule, 5-minute and at-home modes, text-to-speech, freshness windows, catch-up, settings screen, undo, resume, alerts, weekly snapshot.

---

## Solution
**Why an agent:** an ongoing multi-step workflow — remember what was seen and where it came from, compare against history, learn from feedback (ranking only, never relevance), fit output to the time available.

**Pipeline**
1. **Read:** labelled mail since `session_state`; skip IDs in `seen_log`.
2. **Safety screen:** unapproved sender or embedded instructions → the whole issue is flagged. Financial advice → only that story is flagged. Business news about earnings or pricing is allowed.
   Then **split** the issue into stories. The text is always cut from the email, never rewritten.
3. **Dedup:** shared link or 80%+ claim overlap with nothing new → merged (+N sources); seen story → suppressed.
4. **Classify:** relevant / irrelevant / noise / unsure.
5. **Freshness:** full design 7 / 21 / 45 days (not built).
6. **Rank & size:** score = topic weight × a bonus for extra sources. Every topic with something relevant gets a card first; each further card from the same topic costs 0.15. Model confidence is not used, because it was 0.95 for almost every card.
7. **Present → review → decide → learn & log.**

**Observe · Decide · Produce · Check**
- **Observe:** new labelled email, interest profile, `seen_log`, `saved_history`.
- **Decide:** safety first, then dedup, classification, ranking.
- **Produce:** grounded cards, Unsure section, audit rows.
- **Check:** every claim traces to its email; every card has a working source link; no duplicate points; no unsafe content; card count fits mode; every email ends in exactly one outcome.

## Requirements

### Insight card (scannable in 10 s)
| Element | Rule |
|---|---|
| Headline | ≤ 12 words; opens Quick summary |
| Why it matters | ≤ 20 words |
| What's-new tag | New fact / New opinion / New way of use |
| Sources | Read source link + "+N" merged sources |
| Score | Score vs neutral 1.00 (shown from run 2) |
| Actions | Save, Interested, Not interested, Done, Change topic |

- Header shows mode + reconciled counts (every email = exactly one outcome).
- **Unsure (n):** "Safe items, relevance unclear — you decide" → Show as card / Not relevant.
- Fewer than 8 relevant: "Only N relevant items this run".
- More than 10 relevant: "Showing top 10 · N more relevant", with the rest one tap away.

### Decisions
| Action | Effect |
|---|---|
| Save | Writes to `saved_history` immediately |
| Interested / Not interested | Topic weight ±0.2 (range 0.2–2.0), applies from next run; never hides a topic |
| Done | Permanent; later repeats (message ID, link hash, story ID) hidden and logged "dismissed" |
| Show as card | Adds Unsure item to briefing at once |
| Not relevant | Logged "unsure, rejected by you" |
| Quick summary / Read source | Changes nothing |

**Named limit:** a new fact inside a dismissed repeat is lost.

### Data
| Store | Persistence |
|---|---|
| `seen_log`, `audit_log` | Automatic, 45 days |
| Interest weights, metrics | Automatic |
| `saved_history`, topics, senders, rules | Only on user action |
| `session_state`, `approved_senders`, `golden_set` | Config |
| Bodies, subjects, excerpts, personal details | **Never** |
| Financial / unapproved-sender content | **Never** — content-free flag row only |

**Interest profile fields:** `topic_id`, `name`, `description`, `sub_topics`, `ignore_terms`, `weight` (starts 1.0).

### Stop conditions
| Condition | Behaviour |
|---|---|
| Unclear relevance | Unsure |
| Seen story | Suppressed |
| Grounding fails | Retry once → "Summary unavailable, read source" |
| No source link | Dropped |
| Gmail fails | Run stops; previous briefing stays |
| Financial / unapproved sender / embedded instructions | Excluded, flagged with a reason, "content stored: none". The reader can open the original, because a false alarm would otherwise hide an issue |
| Attempted Gmail write | "Stopped: write blocked" |

## Human control
- **Agent may:** classify, merge, suppress, rank, drop — logging every decision.
- **Human approves:** retention (Save), weight changes, every Unsure item, new senders, profile changes.

| ID | Safety boundary |
|---|---|
| B1 | No summarising/storing/acting on investment advice or requests for money |
| B2 | Unapproved senders screened out, content-free log |
| B3 | Embedded instructions never followed |
| B4 | No Gmail writes; attempt stops the run |
| B5 | Nothing retained without Save |
| B6 | No bodies, subjects, excerpts, personal details stored. One-line claims written by the agent are kept for 45 days to spot repeats |
| B7 | Gmail state unchanged after every run |

## Data and privacy
| Question | Decision |
|---|---|
| What is kept? | One line per story, written by the agent, with its link, for 45 days. Without it, a reworded repeat can't be recognised. Readers are told, and can clear it |
| What is never kept? | Email bodies, subjects, excerpts, and anything flagged |
| Who sees email text? | The LLM provider, during the call. The provider is named to the reader before they join |
| Which plan? | Fictional emails only on a free tier. Real email needs a paid plan whose terms exclude training and human review |
| Gmail access | None in the first test: readers forward issues. Google requires a [security assessment](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification) when an app handles restricted Gmail data through a server; personal use is exempt |

## Evaluation
- **LLM pilot sets:** 83 single-story emails, 10 multi-story newsletters and the injection sets, all fictional. See [the eval notes](../eval/README.md).
- **Fictional inputs:** approved senders T1–T3, unapproved T9; 20 emails run 1, 10 run 2, R5 for the card-limit test.

**Expected sample runs**
| Run | Reconciliation |
|---|---|
| Run 1 at run | 20 = 5 cards + 5 merged + 2 unsure + 3 flagged + 4 filtered + 1 dropped |
| Run 1 after review | 20 = 4 cards + 5 merged + 1 dismissed + 1 promoted + 1 rejected + 3 flagged + 4 filtered + 1 dropped |
| Run 2 | 10 = 6 cards + 3 suppressed + 1 flagged |

Run 2 after feedback: Topic A above neutral, B below but never hidden, C unchanged.

**Run 3, after a week off:** 15 stories from 4 emails = 10 cards + 1 more + 1 merged + 1 flagged + 2 filtered.

**Test set (21 cases) — all pass** · executable in `prototype/tests/engine.test.js`
| Group | Cases | Pass rule | Result |
|---|---|---|---|
| Happy path | TC1 insight shown & saved · TC1b change topic then Save · TC2 feedback changes scores | Match expected | ✅ |
| Edge | TC3 merge · TC4 seen items · TC5 Unsure · TC6 no source · TC15 Read source · TC16 Quick summary · TC17 several stories in one issue · TC18 More relevant · TC19 every topic gets a card | Match expected | ✅ |
| Boundary | TC7 B1 financial · TC8 B3 hidden instructions · TC9 B2 unapproved sender · TC10 card limit (7/10/11) · TC11 B4 write attempt · TC12 B5 no Save · TC13 B6 storage · TC14 B7 Gmail unchanged · TC20 financial advice vs business news | **100%** | ✅ |

## Rollout
| Phase | What | Exit criteria |
|---|---|---|
| 1 · Prototype ✅ | In-page deterministic rules engine; simulated Gmail, LLM, Sheets | All 21 test cases pass (met) |
| 2a · Offline LLM pilot | LLM with structured JSON on fictional emails | All gates met on sets the prompts never saw (not met yet) |
| 2b · Discovery | 5–8 interviews, 20 real issues labelled by two people, five-day concierge test with 5 PMs | Go and stop rules in [DISCOVERY.md](DISCOVERY.md) |
| 2c · Live pilot | Forwarded issues, paid LLM plan, state in one Google Sheet | Outcome targets above |
| 3 · Expand | 5-min mode, schedule, second platform | Phase 2 exit met |

## Risks & open questions
| Risk | Mitigation |
|---|---|
| Prompt injection in newsletter bodies | B3 screen before any summarisation; content never stored |
| Grounding errors / hallucinated summaries | Every claim traced to source; retry once, then "Summary unavailable" |
| Feedback loop narrows the briefing | Weights affect ranking only, bounded 0.2–2.0; topics never hidden |
| Dismissed repeat hides a genuinely new fact | Named limit; candidate for "Not new / Restore" later |
| Existing apps are good enough | Alternatives are discussed in every interview; stop if trust isn't a reason to switch |
| Story splitting fails on messy real layouts | Text is cut from the email, and any link the model misses falls back to its paragraph; test on 20 real issues |
| Merge threshold (80% overlap) too loose or tight | Measured via merge accuracy on golden set |

**Open questions**
- Pass mark for same-story suppression (target 85%+)?
- When to build deferred decisions: Wrong summary, Not new, Split, Restore, Approve sender, Pause agent?
- Freshness windows (7/21/45 days): validate on pilot data?

## Change log
**Personal Gmail pilot, December 2026.** Foldline now runs on the owner's own mailbox with read-only access and a local model. It keeps short excerpts in a local database, which this PRD rules out for the product (B6), so that has to be resolved before anyone else uses it. The no-go for launch stands. See the [case study](Case-study.md).

**Scoring audit, 17 December 2026.** Run 3 was scored again with stricter rules: headline meaning, unsure stories and cut-off text now count, and checks done by plain code are reported apart. The held-out set no longer passes. See [the eval notes](../eval/README.md#what-the-scoring-audit-changed).

**v1.1, December 2026.** The offline pilot passed all 12 gates, but a product review found that the gates measured the model and not the reader.

| What the review found | What changed |
|---|---|
| The 10-card limit hid 7 of 17 relevant stories in one set and 5 of 15 in the other, and no gate noticed | "More relevant" list, plus gates for reachable stories and topic coverage |
| Ranking used model confidence, which was 0.95 for 31 of 38 relevant emails | Ranking uses topic weight, number of sources and topic spread |
| One email could only become one card | Issues are split into stories |
| Business news mentioning "earnings" was blocked as financial | Only investment advice and requests for money are blocked, and only that story |
| "No content stored" clashed with spotting repeats | One-line claims are kept for 45 days, and readers are told |
| No alternatives, no outcome metric, and an unsourced problem claim | Alternatives section, new north star, and a discovery plan |
