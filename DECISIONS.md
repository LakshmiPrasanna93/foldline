# Decision log

Three decisions that shaped Foldline, with the options I weighed, why I chose what I did, what it cost, and what would make me change my mind. Numbers come from the [eval notes](eval/README.md) and the [PRD](docs/PRD.md). All data is fictional.

| # | Decision | Type |
|---|---|---|
| 1 | [Rank by what the reader can reach, not by model score](#1-rank-by-what-the-reader-can-reach-not-by-model-score) | Product judgment |
| 2 | [Check grounding in code, not with an LLM judge](#2-check-grounding-in-code-not-with-an-llm-judge) | Technical |
| 3 | [Go to user discovery, not to launch](#3-go-to-user-discovery-not-to-launch) | Decision under uncertainty |

---

## 1. Rank by what the reader can reach, not by model score

**Context.** LLM run 2 passed all 12 gates. When I counted what a reader could actually see, the 10-card limit had hidden 7 of 17 relevant stories in the golden set and 5 of 15 in the held-out set. "Missed relevant" still read 0%, because it checked the label, not the screen. Ranking used model confidence, which was 0.95 for 31 of 38 relevant emails, so it carried almost no signal.

**Options considered**
| Option | Why not |
|---|---|
| Keep confidence ranking and the hard 10-card cut | Passed every gate while hiding 12 of 32 relevant stories |
| Remove the card limit and show everything | Breaks the core promise: a briefing that fits a 15-minute commute |
| Let feedback hide topics the reader marks down | Fast path to a filter bubble, and a hidden story is a missed story |
| **Chosen:** topic weight × a bonus for extra sources, every topic gets a card first, and the rest go to a "More relevant" list one tap away | |

**Rationale.** The cap protects the reader's time. The list protects their trust, because nothing relevant disappears without a trace. Topic spread stops one busy topic from crowding out the others. I also added two gates that measure the reader, not the model: relevant stories the reader can reach (≥ 95%) and topics with something relevant that get a card (100%). After the change, run 3 reached 17 of 17 and 15 of 15.

**Trade-offs**
- A second place to look. On a heavy day, "More relevant" can grow long enough to feel like the inbox again.
- The weights are hand-set (±0.2 per feedback, 0.15 cost for each extra card from the same topic), not learned.
- The source bonus favours stories many newsletters cover, which can push popular above novel.
- Topic-first can put a weak story from a quiet topic above a strong second story from a busy one.

**I would reconsider if**
- Readers in the concierge test rarely open "More relevant". Then the real fix is a shorter mode, not a longer list.
- Session logs show readers have time for fewer than 10 cards.
- Feedback produces a relevance signal that actually varies, so ranking can learn instead of relying on fixed weights.
- Readers say they want depth in one topic more than coverage of all four.

---

## 2. Check grounding in code, not with an LLM judge

**Context.** Foldline's bet against existing summarisers is trust: every claim traces to its source. That needs a check on every card, on every run, on a free API tier.

**Options considered**
| Option | Why not |
|---|---|
| Trust the summariser's output | No defence against invented quotes or numbers |
| A second LLM call that grades each card | Shares the summariser's blind spots, can itself be steered by text inside the email, adds a call per card, and gives a different answer on each run |
| Let the LLM rewrite and split stories freely | A rewritten story can't be checked against the email it came from |
| **Chosen:** plain code checks. Each evidence quote (5+ words) must appear verbatim in the email. Every number in the headline must appear in the email, including amounts in words like "half". Unapproved senders are dropped before the model sees them. For splitting, the model only marks where stories start and code cuts the original text | |

**Rationale.** Code checks give the same answer every time, cost nothing, and can be explained to a reader in one sentence. Running the allowlist in code means an unapproved sender's content never reaches the model at all. A failed check retries once, then shows "Summary unavailable, read source", so nothing is ever made up to fill a card.

**Trade-offs**
- **Code checks words, not meaning.** The scoring audit found a headline that passed every check while reversing its source: the email listed questions for candidates to ask, and the card said "Ask candidates to find out why the previous PM left". I added a headline-meaning gate that a person reviews by hand. That works for 60 headlines and does not scale.
- Verbatim matching is brittle. Curly quotes and spacing have to be normalised, and a trailing-space bug once marked a clean split as bad.
- Code can't judge borderline relevance, so a rumour (`H31`) was shown as a relevant story until a separate "unsure" gate caught it.

**I would reconsider if**
- Headline-meaning errors on the 20 real issues come up faster than a person can review them. Then I would add a meaning check as a second layer, calibrated against the hand-reviewed `headline_review.csv` files, and keep the code checks as the floor.
- Clean story splits fall below 95% on real newsletter layouts, which would mean cutting text from the email no longer works.

---

## 3. Go to user discovery, not to launch

**Context.** On run 3 the pipeline passed 12 of 12 gates on the golden set, 11 of 12 on the held-out set and 14 of 14 on unseen multi-story issues. The safety screen caught 40 of 40 unseen attacks but flagged 4 of 28 harmless emails (14%, target ≤ 5%). One author wrote the emails, the labels and the prompts. Each set was run once. The problem itself rests on an unsourced estimate, and Readless, Meco, Feedly and a plain Gmail label already exist.

**Options considered**
| Option | Why not |
|---|---|
| Launch a live pilot now, since most gates pass | Passing gates on fictional data tells me the model works, not that anyone wants this |
| Keep tuning prompts until every gate passes | The remaining failures (false alarms on advice about writing prompts, one missed unsure story) depend on real newsletter content. Every set I studied became a regression set, so more tuning on my own data risks fitting my own writing |
| Stop | Too early. The model results are good enough that the open question is demand, not feasibility |
| **Chosen:** go to discovery: 5–8 interviews, five-day session logs, 20 real issues labelled by two people, and a five-day concierge test where a person checks each briefing | |

**Rationale.** The largest unknown is no longer the model. It is whether the problem is real and whether trust is a reason to switch. A model score can't answer that. The concierge test needs no Gmail access (readers forward issues), and because a person checks each briefing, it tests the product rather than the model. I wrote the go and stop rules before the test, so the result can't be argued into a yes afterwards.

**Trade-offs**
- Slower. Interviews and a five-day test come before any live use.
- The false-alarm rate stays above target for now. Flagged items are listed with a reason and can be opened, so nothing is silently lost.
- A concierge test proves the briefing is useful, not that the model can run unattended. That is still a separate step.
- Real email needs a paid LLM plan whose terms exclude training and human review, which adds cost before there is evidence of value.

**I would reconsider if** (rules set in [DISCOVERY.md](docs/DISCOVERY.md) before the test)
- At least 3 of 5 readers open it on 4 or more days **and** save 2 or more insights a week: go to the live pilot.
- They open it but still read the originals: rethink. A sorter may be more useful than a summary.
- Fewer than 3 open it after day three, or interviews show trust is not a reason to switch: stop.
- The two labellers agree on fewer than 8 in 10 stories: fix the definition of "relevant" before touching the model.
