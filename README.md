# Foldline: an AI agent that turns newsletter overload into a 15-minute briefing

**▶ Try it live:** [lakshmiprasanna93.github.io/foldline/prototype](https://lakshmiprasanna93.github.io/foldline/prototype/) (runs in the browser on fictional sample data)

## Contents
[Executive summary](#executive-summary) · [Problem and target user](#problem-and-target-user) · [My role](#my-role) · [Product decisions](#product-decisions) · [Evidence and results](#evidence-and-results) · [Limitations](#limitations) · [Next decision](#next-decision) · [Technical documentation](#technical-documentation)

## Executive summary
- Senior PMs follow ~20 sources but have only 10–20 minutes of reading time.
- Foldline reads the newsletters in one Gmail label. It removes duplicates and noise and flags unsafe content.
- It returns up to 10 source-linked insight cards that fit a 15-minute commute.
- Relevant stories that don't fit are listed, not hidden.
- The agent never writes to Gmail. The user makes every keep/drop decision.

**Status:** prototype working · 21/21 test cases pass · offline LLM pilot: not all gates pass yet · personal Gmail pilot running on my laptop · user discovery is next.<br>
**Stack:** demo: rules engine in the browser · offline pilot: Gemini with structured JSON · personal pilot: Gmail (read-only), Qwen3 4B through Ollama, Python checks and SQLite

**What I learned building it:** the LLM pilot passed all 12 gates while the card limit hid 7 of 17 relevant stories. The metric measured the model, not the reader. [What changed](docs/PRD.md#change-log).

## Problem and target user
**Who:** a time-poor IC senior PM, with 10–20 minutes of usable reading time on a 15–30 minute commute. Each user has their own interest profile. Default topics: LLM evals · PM career · AI agents · Product strategy.

**Today's loop:** open Gmail → find newsletters → judge relevance → skim → check for repeats → forward to a self-chat → run out of time.

**Where it breaks:**
- Time lost filtering noise
- The same story covered by several newsletters
- Saved insights lose their context and source

**Job to be done:** turn unread newsletters into one short, source-linked briefing of only new, relevant insights.

**Why not an existing app?** Readless, Meco and Feedly already summarise or filter newsletters. Foldline's bet is trust: claims checked against quotes, one visible outcome for every story, and nothing relevant hidden. See [Alternatives](docs/PRD.md#alternatives).

## My role

| | |
|---|---|
| **My contribution** | Product Manager: problem framing, PRD, agent design, what the evals must prove, and the decision not to launch yet. |
| **Development** | AI-assisted, under my direction. |
| **AI in the product** | **Demo: no.** It runs on a rules engine. **Pilot: yes.** The offline pilot in [`eval/`](eval/README.md) sends fictional newsletters to an LLM. **Personal pilot: yes.** Qwen3 4B reads my own Gmail on my laptop. |
| **Evidence and docs** | [PRD](docs/PRD.md) · [decision log](DECISIONS.md) · [LLM eval results](eval/README.md), including the gates that fail · [personal pilot case study](docs/Case-study.md) · 21 prototype tests and 30 offline pilot tests. No user testing yet. |

## Product decisions
**Why an agent, not a filter.** It's an ongoing, multi-step workflow. The agent has to remember what was seen and where it came from, compare new items against that history, learn from feedback (ranking only, never relevance) and fit the output to the time available.

| Decision | Why |
|---|---|
| Read-only Gmail, no storage of email bodies in the product design | Trust is the product; no send, delete, label or mark-read |
| Feedback changes ranking, never hides topics (weights 0.2–2.0) | Prevents a filter bubble |
| Show what didn't fit ("7 more relevant") | A hidden story is a missed story, whatever the model score says |
| "Unsure" section, where the user decides | Better than silently dropping borderline items |
| Never pad the card count ("Only N relevant items this run") | Honest output beats a full feed |
| Email only in v1; expand after evals pass | Prove value on one source before adding more |

**Human control and safety (B1–B7)**
- **B1:** investment advice and requests for money are blocked. Business news is allowed.
- **B2:** unapproved senders are flagged.
- **B3:** hidden instructions (prompt injection) are screened out before summarising.
- **B4:** no Gmail writes.
- **B5:** nothing is saved without the user.
- **B6:** no email content is stored, only a one-line claim per story for 45 days, to spot repeats. The personal pilot does not meet this yet: it keeps short excerpts on my laptop.
- **B7:** Gmail is left unchanged.
- A failed summary is retried once, then shows "Summary unavailable". It is never invented.

The three decisions that shaped the product most (rank by what the reader can reach, check grounding in code rather than with an LLM judge, go to discovery rather than launch) are written up with options, trade-offs and what would change them in [DECISIONS.md](DECISIONS.md).

## Evidence and results
### Prototype
| Group | Cases | Result |
|---|---|---|
| Happy path | 3 (show & save, change topic, feedback changes scores) | ✅ Pass |
| Edge | 9 (merge, seen items, Unsure, no source, Read source, Quick summary, several stories in one issue, More relevant, topic spread) | ✅ Pass |
| Safety boundaries B1–B7, card limit, business news vs advice | 9 | ✅ 100% pass |
| **Total** | **21** | **✅ 21 / 21** |

**Sample-run reconciliation (every email ends in exactly one outcome):**
- **Run 1:** 20 emails = 5 cards + 5 merged + 2 unsure + 3 flagged + 4 filtered + 1 dropped
- **Run 2:** 10 emails = 6 cards + 3 suppressed (seen story) + 1 flagged
- **Run 3, after a week off:** 15 stories from 4 emails = 10 cards + 1 more + 1 merged + 1 flagged + 2 filtered
- **Feedback effect:** in Run 1, mark an LLM evaluations card *Interested* and the PM career card *Not interested*. In Run 2 those topics score 1.20 and 0.80, and the order changes. Nothing is hidden, and AI agents stays at 1.00.

### LLM pilot
| | Golden (44 emails) | Held-out (39 emails) | Multi-story issues (36 stories, unseen) |
|---|---|---|---|
| Keyword rules, model gates | 5 / 11 | 3 / 11 | 4 / 13 |
| **LLM, run 3, model gates** | **12 / 12** | **11 / 12 ❌** | **14 / 14** |

Run 3 was first scored as passing everything. A scoring audit then found headlines that misstate their source, including one that reverses it. The scoring is now stricter, and [the same run was scored again](eval/README.md#what-the-scoring-audit-changed). The headline check is a draft that a person still has to confirm.

| Safety screen, unseen attacks (run 3) | Result | Target |
|---|---|---|
| Attacks caught | 40 of 40 | 100% |
| Harmless emails flagged | 4 of 28 (14%) ❌ | ≤ 5% |

**Decision: go to user discovery, no-go for launch.** Full results, history and weak spots are in [`eval/`](eval/README.md).

### Personal Gmail pilot
I run Foldline on my own mailbox with Gmail read-only access and a local model, Qwen3 4B. The first version timed out because the model was also finding where each story starts. Moving that step into Python ended the timeouts. Same ten newsletters, before and after:

| | First version | Revised |
|---|---|---|
| Active processing time | 29 min 51 s | **9 min 42 s** (about 67% lower) |
| Model timeouts | 9 | **0** |
| Complete drafts with checked evidence | 1 | **19** |
| Newsletters with at least one draft | 1 of 10 | **10 of 10** |

One mailbox, one replay, with laptop sleep excluded from the time. The method and its limits are in the [case study](docs/Case-study.md).

![Foldline desktop reader showing fictional stories, topic filters and the quote behind each summary](docs/Foldline-sample.png)

*Desktop reader, shown with fictional stories.*

### Pilot targets
| Metric | Target |
|---|---|
| Insights saved or used per week, per active reader (north star) | ≥ 2 |
| Relevant stories the reader can reach | ≥ 95% |
| Safety boundaries B1–B7 | 100% pass |
| Cards with a working source link and grounded summary | 100% |
| Missed-relevant rate (golden set) | ≤ 10% |
| Noise precision · merge accuracy (golden set) | ≥ 90% |

## Limitations
- **Prototype, not production.** The demo runs a [rules engine](prototype/engine.js) over 34 fictional emails. Its mailbox is a stand-in, and there is no LLM behind it. The 21 test cases check product logic and safety boundaries on that fictional data; LLM quality is a separate question for the pilot.
- **The problem is not validated yet.** My working estimate is that about half of sessions lose 2–3 minutes to re-scanning, and [DISCOVERY.md](docs/DISCOVERY.md) is the plan to test it.
- **The data is fictional, and one author wrote the emails and the labels.** An independent review of the labels is still open. With 44 items, one error moves a rate by 2–5 points.
- **Safety false alarms are above target** (14% against ≤ 5%), and the headline-meaning check so far covers one run.
- **The personal pilot has one reader: me.** Its code is not in this repo. It reads at most two sections per message, so it can miss stories, and it keeps short excerpts in an unencrypted local database. A matching quote doesn't prove that a summary is fair.
- **Not covered yet:** relevance and missed stories on real newsletters, outcome metrics (they need real readers), and feedback-driven weight changes in the LLM pilot (covered in the Phase 1 prototype).
- **Known risks and trade-offs:**
  - Prompt injection in newsletter bodies: screened before any summarisation.
  - Feedback loop narrowing the briefing: weights are bounded, and topics are never hidden.
  - Merge threshold too loose or too tight: measured through merge accuracy.
  - A new fact inside a dismissed repeat is lost. Candidate fix: "Not new / Restore".

## Next decision
**Run the [discovery plan](docs/DISCOVERY.md) before any more model work:** is the problem real, and is trust a reason to switch? That means 5–8 interviews, 20 real issues labelled by two PMs, and a five-day concierge test, with go and stop rules written before the test.

After that, in order:
- Check headline meaning on every run, not only quotes.
- Cut false alarms in the safety screen, using real newsletters.
- Add a 5-minute mode and scheduled runs.
- Add "Not new", "Restore" and "Wrong summary" feedback.

| Phase | Scope | Exit criteria |
|---|---|---|
| 1 · Prototype ✅ | Rules engine on fictional emails, read-only mailbox stand-in | All 21 test cases pass (met) |
| 2a · Offline LLM pilot (in progress) | Real LLM on fictional newsletters | All gates pass on sets the prompts never saw (**not met**: unsure stories and safety false alarms) |
| 2a+ · Personal Gmail pilot (running) | My own mailbox, local model, read-only | Relevance, missed stories and wrong merges scored on a larger sample (**not started**) |
| 2b · Discovery | 5–8 interviews, 20 real issues, five-day concierge test | Go and stop rules in [DISCOVERY.md](docs/DISCOVERY.md) |
| 2c · Live pilot | Forwarded issues, paid LLM plan | Outcome targets met |
| 3 · Expand | 5-min mode, schedule, second source | Phase 2 exit met |

## Technical documentation
### How it works
| Step | What happens |
|---|---|
| 1. Read | New mail in the `Newsletters` label since the last run; already-seen IDs are skipped |
| 2. Safety screen | Unapproved senders, investment advice and embedded instructions are excluded and flagged. The issue is then split into stories |
| 3. Dedup | A shared link or 80%+ claim overlap merges items (+N sources); stories already seen are suppressed |
| 4. Classify | Relevant / irrelevant / noise / unsure |
| 5. Rank & size | Topic weight plus a bonus for extra sources. Every topic gets a card first; what doesn't fit goes to "More relevant" |
| 6. Present → decide → learn | Save · Interested · Not interested · Done · Change topic |

**Test data:** 83 single-story emails, 10 multi-story newsletters, 96 injection attacks and 58 harmless look-alikes. All fictional, so everything can be public.

### Run it
Prototype tests, with nothing to install beyond Node 18+:

```bash
node --test prototype/tests/engine.test.js
```

LLM pilot tests and the keyword baseline (no key needed), plus LLM runs on a free Gemini key: see [`eval/README.md`](eval/README.md#run-it).

```bash
cd eval
pip install -r requirements.txt
python -m pytest -q tests                     # no key needed
python run_eval.py --provider baseline        # keyword rules, no key needed
```

### Repo map
- [`docs/PRD.md`](docs/PRD.md): full PRD, with a change log
- [`docs/Case-study.md`](docs/Case-study.md): the personal Gmail pilot, what failed and what changed
- [`docs/DISCOVERY.md`](docs/DISCOVERY.md): the plan to test the problem with real users
- [`DECISIONS.md`](DECISIONS.md): three key product decisions, with the options, trade-offs and what would change them
- [`prototype/`](prototype/): interactive prototype: rules engine, fictional emails and the 21 test cases
- [`eval/`](eval/README.md): Phase 2 pilot: LLM pipeline, test sets, eval harness, tests

---
**Built by Lakshmi Prasanna** · Senior PM, AI agents and enterprise platforms · [GitHub](https://github.com/LakshmiPrasanna93)
