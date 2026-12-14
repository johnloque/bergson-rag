---
type: hot
updated: 2026-12-14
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

## Done 2026-12-13/14
- Stable passage ids (dec-stable-passage-ids): bergson_1907_EC_s3_p15; scripts/migrate_ids.py rewrites stored ids.
- dec-sampled-blind-review: random blind review of 20 accepted (kappa 0.62); targeted review of the 20 passages
  weighing most on rerank vs hybrid done by the user (16/20 agree, kappa 0.73).

## In progress (branch feat/pooled-judgments, PR #86, worktree bergson-rag-wt-pooled)
- main merged in, judgment files and questions.yaml migrated to the stable ids, scripts switched to parse_passage_id.
- Simulation rerun with the 40 user grades fixed: rerank > hybrid robust on nDCG@10 (97-100%) and MRR@10 (100%)
  (src-simulation-of-the-agent-s-grading-errors-on-the-re). Run it with `--db` and `--chunks-dir` of the main
  worktree (this one has no data).

## Next step
- Move the 461 agent grades and the user's 40 into questions.yaml with their origin, then a new replay
  (task-judge-the-unjudged-pooled-passages).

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
