---
id: src-user-direction-on-the-question-set-extension
type: source
title: User direction on the question set extension
summary: 'Conversation of 2026-12-06/07: 28 questions kept, questions.yaml as only reference, how to read
  intervals and p-values.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-06 and 2026-12-07
consulted_on: 2026-12-07
entities:
- concept-question-set
- brick-retrieval-metrics
---

- Kept 28 of 50 candidate questions, reworded some, and corrected one inverted answer.
- Validated removing eval/gold_dataset.csv, its loader and the reranking comparison script: eval/questions.yaml is the only reference.
- Validated dec-retrieval-first-eval (2026-12-07), and asked to align the sweep's candidates with the engine's.
- Graded the first pooled batch (5 questions, 65 passages), more generously than proposed at the 1/2 boundary.
- Validated counting only grade 2 passages in recall and MRR (dec-central-passages-count-as-found).
- Will probably not have time to review the pooled passages of every question; validated dec-sampled-blind-review.
- Asked to record how to read the intervals and p-values (rule-read-replay-statistics).
