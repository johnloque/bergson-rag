---
type: hot
updated: 2026-12-14
---

# Hot context

## Done
- Phase 2 reached (dec-stable-passage-ids): passage ids bergson_1907_EC_s3_p15, two ingestions identical.
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Replay: `uv run --group eval python -m
  eval.scripts.run_replay` (exp-s7-eval-tool), 40 questions (rule-read-replay-statistics).
- Spikes done: S1 (Qdrant stays), S5, S7, S10, S11 (dissect v3, nDCG@10 0.867 vs 0.752). S8 waits for q-hardware.

## In progress (branch feat/two-level-ontology, from docs/roadmap-at-t0)
- dec-two-level-ontology-v1-core-and-history-of-thought decided: core plus history of thought (AIF, OntoClean,
  LRMoo, InPhO; Grenon and Garbacz unread), `locuteur` per piece of evidence, evidence.jsonl format.
- User grading eval/judgments_blind2.md (untracked copy in the main worktree; grades go back to PR #86).

## Other branches
- PR #86 (pooled judgments, draft, worktree bergson-rag-wt-pooled): eval/judgments_blind2.md (20 passages,
  rerank vs hybrid) waits for the user's grades; optional, see task-judge-the-unjudged-pooled-passages. Rebase on
  main, then run scripts/migrate_ids.py on its judgment files.
- docs/frontend-assistant-ui uses legacy ids: same migration after rebase. Old worktrees (bergson-rag-s11,
  bergson-rag-wt-s1-store) no longer match the shared Qdrant index.

## Next step
- Step 1 of dec-schema-canonicalisation-protocol: a definition per type and relation (domain, range, Bergson
  example, counter-example), the annotation guide of S4. Then S4 on 40 passages in the evidence.jsonl format,
  which also gives the double labelling of MATTER; full extraction (phase 6) only if S4 meets its criteria.
  S9 after S4.

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection; a separate test collection would be safer.
- One unidentified flaky frontend test (1 failure in 10 runs).

## Open questions
- dec-opencode-providers to validate; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-ontology-schema-validation; q-review-budget; q-corpus-license; q-local-model-tool-loop;
  q-lexical-resource-license.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends,
  dec-retrieval-first-eval, dec-stable-passage-ids, dec-vector-roles, dec-ppr-propagation.
