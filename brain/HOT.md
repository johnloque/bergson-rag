---
type: hot
updated: 2026-12-09
---

# Hot context

## Done 2026-12-02/07
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Generation through OpenCode or the user's
  Claude Code (dec-two-generation-backends); local LLM code removed (ms-phase9-local-llm-cleanup reached).
- Spike S7 passed (exp-s7-eval-tool): `uv run --group eval python -m eval.scripts.run_replay`, offline,
  deterministic; needs Qdrant running. Reranker batch size 1 (dec-rerank-batch-size).
- 40 typed questions in eval/questions.yaml, the only reference; read results with rule-read-replay-statistics.
- Spike S5 passed with Claude Code (exp-s5-mcp): trial MCP server in src/mcp_server/; whole passages
  (dec-whole-passages). S8 (OpenCode, local model) waits for a Mac mini with 48 GB (q-hardware).

## Done 2026-12-08
- Spike S1 done (exp-s1-store): Qdrant stays, behind Store (dec-store-interface).
- Graph: dec-ppr-propagation, dec-ppr-modes, dec-vector-roles; fastText for proche_de (stack-fasttext).
- S9 planned after S4 (exp-s9-graph-queries); S10 planned (exp-s10-lexical-kinship).

## Done 2026-12-09
- Branch exp/s10-lexical-kinship, from main, uncommitted. S10 run once:
  `uv run --group eval python -m eval.scripts.lexical_kinship build`, then `report`; extract of
  fastText vectors in data/processed/fasttext/ (98 MB), source file in models_cache/fasttext/.
- S10 done (s10_lexical_kinship_20261209T164452Z.md): criterion met by the user's judgement; fields of
  20 neighbours pruned by the agent; light field over-represented around no concept; groups separate words.
- Decided with the user: terms enter by their ColBERT vector in the question, never by comparing the
  sentence vector with occurrence vectors (dec-ppr-propagation, dec-vector-roles revised).
- Decided: field weight = similarity to the seed word x idf, passages ranked by BM25 over the field
  (dec-weight-of-a-lexical-field-in-a-passage).
- Over-representation test written for the user, who wants it explained again regularly:
  rule-how-to-read-the-field-over-representation-test. Explain from that note when asked.
- Decided: a query word absent from the corpus enters by its fastText neighbours, low weight, filtered by the agent.

## Other branches
- docs/frontend-assistant-ui (committed, not pushed): frontend decisions, all proposed, on top of
  feat/pooled-judgments (PR #86, draft). Rebase it once #86 is merged.
- Pooled judgments (on #86): waiting for the user's 40 blind grades (eval/judgments_blind1.md).

## Next step
- S10 in PR #88. S11 planned (exp-s11-agent-query-strategy) on exp/s11-agent-query-strategy, stacked on it.
- Design choices fixed until further notice; grouping to become an agent tool
  (task-expose-the-grouping-of-words-around-a-concept-as-a).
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
  dec-retrieval-first-eval, dec-vector-roles, dec-ppr-propagation, lim-sequential-ids.
