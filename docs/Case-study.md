# Foldline • From newsletter overload to a reviewable daily briefing

**Product management · Local AI · Evaluation design · Privacy**

[Try the fictional-data prototype](https://lakshmiprasanna93.github.io/foldline/prototype/) · [Project overview](../README.md)

![Foldline desktop reader showing fictional examples, topic filters and evidence](Foldline-sample.png)

*The preview uses fictional stories. The public prototype demonstrates the reading workflow. The personal Gmail pilot runs locally, and its code is not in this repository.*

**Role:** Product Manager. **Development:** AI-assisted, under my direction.

## The reader's problem

A product manager following several newsletters needs to decide what deserves attention before the next meeting. A concise AI summary helps only when the reader can see what supports it, compare competing accounts and recover something the filter missed.

## What I built

I designed a desktop briefing with source-linked drafts, a short explanation of why each story matters and a quote from the original email. Readers can filter by topic, compare versions, keep a draft or dismiss it locally. The prototype and the private pilot have separate data paths.

The private pilot reads Gmail with read-only OAuth. Python scans the decoded body, ranks linked passages and selects up to two candidate sections per message. Qwen3 4B runs through local Ollama. A separate safety screen precedes classification. The model selects a numbered passage, then Python retrieves the matching text and checks quotes and numeric claims. The desktop reader groups overlaps without deleting the originals. SQLite stores review state outside the source repository.

## What failed and what changed

The first implementation asked the model to find section boundaries on a CPU. Nine requests timed out. Moving section detection into Python made the model workload smaller. That change exposed a second failure. An intermediate run produced 14 matching quotes and zero complete summaries.

I changed the model output requirements and separated quote validation from summary completeness. A draft counts as complete only when it includes a headline, a reason to care and validated evidence.

| Same 10 newsletters | Initial pilot | Revised pilot |
|---|---:|---:|
| Elapsed time excluding recorded laptop sleep | 29 min 51 s | 9 min 42 s |
| Model timeouts | 9 | 0 |
| Complete drafts with validated evidence | 1 | 19 |
| Messages represented by at least one validated draft | 1 of 10 | 10 of 10 |

The revised edition displayed 16 grouped stories from 19 drafts. Readers can compare versions and undo grouping.

## How to interpret the numbers

These are measurements from one personal pilot on the same ten selected messages. The revised run took 13 h 43 min 37 s wall time, including 13 h 33 min 55 s of Windows sleep. Removing that interval gives approximately 67% lower active elapsed time. Candidate selection also changed, from 28 candidates to 20, so the comparison measures the combined workflow. It does not isolate model speed or establish a general performance guarantee.

The pilot reads at most two sections per message, so a long newsletter can hold relevant stories it never drafts. The results in the [offline LLM evaluation](../eval/README.md) come from a different model, Gemini, and do not describe Qwen3 4B.

A matching quote does not prove the summary represents the source fairly. The next evaluation should independently score relevance, attribution, missing stories and false duplicate merges across a larger sample. The intended 15-minute reading experience still needs user testing.

## Privacy boundaries

The pilot keeps inference on the laptop. Tokens use Windows user-level protection. Review records and short excerpts remain in a local, unencrypted SQLite database. That is looser than the [product requirement](PRD.md#data-and-privacy) to never store excerpts. It is acceptable only while I am the sole reader, and has to be resolved before anyone else uses it. No real mail, addresses, Gmail message links, private logs, tokens or local databases are included in this case study.
