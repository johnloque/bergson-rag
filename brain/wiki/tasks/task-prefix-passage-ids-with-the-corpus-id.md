---
id: task-prefix-passage-ids-with-the-corpus-id
type: task
title: Prefix passage ids with the corpus id
summary: Passage ids start with the corpus id (bergson_) so that no id assumes a single corpus; question
  set, judgments and index migrated.
status: todo
priority: p2
created: &id001 2026-12-11
updated: *id001
entities:
- concept-mediatheque
---

After S11. Rewrites every id: eval/questions.yaml, judgment files, data/eval.db, Qdrant payloads, graph, tool examples. Suggested to Claude: do it in the same migration as dec-stable-passage-ids, so the question set is migrated once (dec-retrieval-engine-reusable-for-the-whole-media-libr).
