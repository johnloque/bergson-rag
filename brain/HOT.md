---
type: hot
updated: 2026-12-11
---

# Hot context

## Done 2026-12-02/08
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks); generation via OpenCode or Claude Code
  (dec-two-generation-backends). Replay: `uv run --group eval python -m eval.scripts.run_replay`
  (exp-s7-eval-tool), 40 questions in eval/questions.yaml (rule-read-replay-statistics).
- S5 passed (exp-s5-mcp, dec-whole-passages); S8 waits for hardware (q-hardware). S1: Qdrant stays
  (dec-store-interface). Graph: dec-ppr-propagation, dec-ppr-modes, dec-vector-roles.

## Done 2026-12-09
- S10 (PR #88, s10_lexical_kinship_20261209T164452Z.md) passed; fastText extract in data/processed/fasttext/.
- Terms enter by their ColBERT vector (dec-ppr-propagation, dec-vector-roles); field weight and ranking:
  dec-weight-of-a-lexical-field-in-a-passage. Re-explain the over-representation test when asked, from
  rule-how-to-read-the-field-over-representation-test.

## S11 done 2026-12-11 (worktree /Users/michel/Dev/bergson-rag-s11, not committed)
- exp-s11-agent-query-strategy: D (dissect v1) passes, nDCG@10 0.752 to 0.846/0.827, recall 36/36; C (one
  step of sub-questions) does as well (0.852/0.883).
- Skill revised (dec-dissect-skill, revision 2026-12-11): one pass of sub-questions, no author named; v1
  frozen in eval/s11/dissect_v1.md. Variant E1 matches D (nDCG@10 0.844), report 20261211T091001Z.
- Skill v3 (G): passages ranked by relevance and listed before the answer; nDCG@10 0.867, at C's level,
  F (v2 without answer) 0.870; report 20261211T182212Z. Not yet decided: split dissect (advised: no).
- report re-parses stored answers (24 D lists had never been re-read after the `Passages :` fix).

## Decided 2026-12-11 (proposed): reusable engine
- dec-retrieval-engine-reusable-for-the-whole-media-libr: engine to become generic (kb-core), extracted
  only for a second consumer. After S11, in this order: task-prefix-passage-ids-with-the-corpus-id
  (with dec-stable-passage-ids, one migration), task-per-corpus-configuration-layer,
  task-two-level-ontology-core-and-philosophy, task-configurable-author-references-mcp-tool-texts-incl
  (rerun S11 D afterwards). task-corpus-id-in-the-retrieval-trace: done in the S11 log only.

## Other branches
- docs/frontend-assistant-ui (committed, not pushed): frontend decisions, all proposed, on top of
  feat/pooled-judgments (PR #86, draft). Rebase it once #86 is merged.
- Pooled judgments (on #86): waiting for the user's 40 blind grades (eval/judgments_blind1.md).

## Next step
- Commit and PR for S11, then the four tasks above in order.
- Then the Problem-type schema before S4 (task-propose-the-ontology-schema-with-a-problem-type),
  to align with the two-level ontology task; S9 after S4.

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
  dec-retrieval-first-eval, dec-vector-roles, dec-ppr-propagation, lim-sequential-ids.
