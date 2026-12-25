---
id: dec-central-passages-count-as-found
type: decision
title: Only central passages count as found
summary: recall@k, MRR@10 and work coverage count grade 2 passages only; grade 1 passages count in nDCG@10
  only.
status: active
decided_on: 2026-12-07
created: &id001 2026-12-07
updated: *id001
verified: checked
verified_on: 2026-12-07
entities:
- brick-retrieval-metrics
- concept-question-set
- stack-ranx
sources:
- src-user-direction-on-the-question-set-extension
- src-retrieval-replay-report-after-the-first-judged-bat
rejected_options:
- any graded passage counts as found (rule until 2026-12-07)
---

Grades: 2 = the passage answers the question, 1 = it adds something useful, 0 = judged irrelevant (`irrelevant` list). A passage in neither list was never judged and counts as 0; the report gives their number.

- recall@k: share of questions with at least one grade 2 passage in the top k.
- MRR@10: from the rank of the first grade 2 passage. Work coverage@10: at least one grade 2 passage per expected work.
- nDCG@10: all grades, 2 weighing twice 1.

Why: pooled judgments add many grade 1 passages. If one were enough, recall would rise with each judged batch while the engine stays the same.

Consequences: every answerable question needs a grade 2 passage (checked at loading). recall and MRR of replays before 2026-12-07 evening are not directly comparable; stored rankings in data/eval.db can be rescored. Implementation: `Question.central`, ranx metrics with `-l2`, same rule in the RRF sweep.
