---
id: task-prefix-passage-ids-with-the-corpus-id
type: task
title: Prefix passage ids with the corpus id
summary: Passage ids start with the corpus id (bergson_) so that no id assumes a single corpus; question
  set, judgments and index migrated.
status: done
priority: p2
milestone:
- ms-phase2-stable-corpus
created: 2026-12-11
updated: 2026-12-13
done_on: 2026-12-13
entities:
- concept-mediatheque
- ms-phase2-stable-corpus
- brick-stable-passage-ids
---

After S11. Rewrites every id: eval/questions.yaml, judgment files, data/eval.db, Qdrant payloads, graph, tool examples. Suggested to Claude: do it in the same migration as dec-stable-passage-ids, so the question set is migrated once (dec-retrieval-engine-reusable-for-the-whole-media-libr).

Done 2026-12-13 with dec-stable-passage-ids: questions.yaml, data/eval.db, data/app.db, Qdrant, tool texts and
tests migrated. Judgment files of feat/pooled-judgments are migrated when that branch is rebased.
