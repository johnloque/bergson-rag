---
type: hot
updated: 2026-12-13
---

# Hot context

## Done 2026-12-02/11
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks); generation via OpenCode or Claude Code
  (dec-two-generation-backends). Replay: `uv run --group eval python -m eval.scripts.run_replay`
  (exp-s7-eval-tool), 40 questions in eval/questions.yaml (rule-read-replay-statistics).
- S5 passed (exp-s5-mcp, dec-whole-passages); S1: Qdrant stays (dec-store-interface); S10 passed (PR #88);
  S8 waits for hardware (q-hardware). Graph: dec-ppr-propagation, dec-ppr-modes, dec-vector-roles.
- S11 merged (PR #90, exp-s11-agent-query-strategy, dec-dissect-skill): dissect v3 nDCG@10 0.867 vs 0.752.
  Not yet decided: split dissect (advised: no).
- dec-retrieval-engine-reusable-for-the-whole-media-libr (proposed): four tasks in order, see Next step.

## Done 2026-12-13 (branch refactor/stable-prefixed-passage-ids, not committed)
- dec-stable-passage-ids active, user's choice of format: passage bergson_1907_EC_s3_p15, chunk
  bergson_1907_EC_s3_c15, numbering per section; content_sha per passage; data/id_history.csv.
  task-prefix-passage-ids-with-the-corpus-id done, lim-sequential-ids treated.
- Scripts: build_id_history.py (all 2,164 passages matched by hash), migrate_ids.py (idempotent, follows
  later renumberings). Migrated: questions.yaml, data/eval.db, data/app.db, code, tests, MCP tool texts.
- Anthology TEXTS keyed by section (each of the 17 dated texts is one section), Python and frontend.
  Citations: "…, section 3, paragraphe 15"; anthology texts: "… — text (year), paragraphe 8".
- Phase 2 criterion: two ingestions give identical ids and hashes (checked).
- Fast tests green (Python 183 + 11 new, frontend 126).

## In progress
- Commit and PR for this branch. Index rebuilt (2,164 points, 28 min); replay 20261213T115841Z equals the
  reference (recall@10 delta 0); 5 hybrid rankings swap RRF ties (broken by point id). All tests green.
- PR #86: user graded B1-B20, accepted; simulation done; step 5 sheet eval/judgments_blind2.md (20
  passages on rerank vs hybrid) waits for the user's grades (worktree bergson-rag-wt-pooled).

## Other branches
- PR #86 (pooled judgments, draft) and docs/frontend-assistant-ui use legacy ids: after rebasing on this
  work, run scripts/migrate_ids.py on their judgment files. The shared Qdrant index will no longer match
  them, nor the old worktrees (bergson-rag-s11, bergson-rag-wt-s1-store).
- eval/s11/dissect_v1.md kept frozen with its legacy example id.

## Next step
- Finish this PR, then task-per-corpus-configuration-layer, task-two-level-ontology-core-and-philosophy,
  task-configurable-author-references-mcp-tool-texts-incl (rerun S11 D afterwards).
- Then the Problem-type schema before S4 (task-propose-the-ontology-schema-with-a-problem-type); S9 after S4.

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection; a separate test collection would be safer.
- One unidentified flaky frontend test (1 failure in 10 runs).

## Open questions to settle first
- Validate dec-opencode-providers; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-ontology-schema-validation; q-review-budget; q-corpus-license; q-local-model-tool-loop;
  q-lexical-resource-license.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends,
  dec-retrieval-first-eval, dec-stable-passage-ids, dec-vector-roles, dec-ppr-propagation.
