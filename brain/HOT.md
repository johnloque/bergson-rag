---
type: hot
updated: 2026-12-08
---

# Hot context

## Done 2026-12-02/04
- Memory initialised, docs rewritten at T=0; corpus pinned at bergson-synoptique 039143d (2,164 chunks).
- Generation goes through OpenCode or the user's Claude Code (dec-opencode-generation-harness,
  dec-two-generation-backends); local LLM code removed (ms-phase9-local-llm-cleanup reached).
- Ontology and evaluation decisions validated from the literature (dec-semantic-proximity-layer,
  dec-passage-nodes-ppr, dec-diachronic-weighting, dec-eval-priorities).
- HOT.md staleness hooks count git changes; not yet copied into .claude/skills/engramm/scripts/.

## Done 2026-12-06
- Spike S7 passed (exp-s7-eval-tool): `uv run --group eval python -m eval.scripts.run_replay`, 85 s for 12
  questions, offline, deterministic, Markdown report plus data/eval.db. Needs Qdrant running.
- ranx for metrics only, scipy for intervals and tests (lim-ranx-fisher-not-reproducible).
- Reranker batch size: RERANK_BATCH_SIZE, default 1 instead of 32, same rankings (dec-rerank-batch-size).

## Done 2026-12-07
- 40 typed questions in eval/questions.yaml, the only reference; gold_dataset.csv, run_eval.py and
  run_reranking_comparison.py removed (task-write-new-questions done).
- Replay reports work coverage and abstention. recall@10 / nDCG@10 on 36 answerable questions: hybrid
  0.972 / 0.695, hybrid + rerank 0.972 / 0.752 (p = 0.054). Read with rule-read-replay-statistics.
- dec-retrieval-first-eval active; its regression gate is checked by hand. The RRF sweep uses the engine's 50
  candidates per channel.
- Two slow tests had stale examples (RRF k changed in August; passage now 6th): re-derived, passing.
- Spike S5 passed with Claude Code (exp-s5-mcp): trial MCP server in src/mcp_server/, tools search and read_span,
  same rankings as the engine. Whole passages up to 800 words, not 80-word excerpts (dec-whole-passages).
- OpenCode is checked in S8 with a local model, once the user has a Mac mini with 48 GB (q-hardware).

## Done 2026-12-08
- Spike S1 done (exp-s1-store): LadybugDB ranks like Qdrant, but its word index misses rows after a
  crash and its PPR does not load on macOS arm64. Qdrant stays, behind Store (dec-store-interface).
- Graph: dec-ppr-propagation, dec-vector-roles; structured queries in S9 after S4; word kinship in S10, next.

## In progress
- One unidentified flaky frontend test (1 failure in 10 runs).
- Offered: draft the approval request to Anthropic.

## Next step
- Phase 0 spikes: S1, S5 and S7 done; S8 OpenCode waits for hardware (no experiment note yet).
- Phase 1: triage the unjudged pooled passages (task-judge-the-unjudged-pooled-passages).
- Schema proposal with a Problem type, before S4 (task-propose-the-ontology-schema-with-a-problem-type).

## To check
- exp-s3-dense: its success criterion (8 of 12 in the dense top 10) is already met, dense finds 10; raise it
  before running the spike (lim-dense-misses-framed-queries, corrected).
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection; a separate test collection would be safer.

## Open questions to settle first
- Validate dec-opencode-providers; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-ontology-schema-validation; q-review-budget; q-corpus-license; q-local-model-tool-loop.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-opencode-generation-harness,
  dec-opencode-providers, dec-two-generation-backends, dec-retrieval-first-eval, lim-sequential-ids.
