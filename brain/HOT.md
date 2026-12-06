---
type: hot
updated: 2026-12-06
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
- Baseline at n=12, recall@10 / nDCG@10: hybrid 0.917 / 0.767, hybrid + rerank 0.917 / 0.853; no difference
  significant. task-bootstrap-intervals done.

## In progress
- One unidentified flaky frontend test (1 failure in 10 runs).
- Offered: draft the approval request to Anthropic.

## Next step
- Phase 0 spikes: S5 MCP (exp-s5-mcp), then S8 OpenCode (no experiment note yet).
- User: write the new evaluation questions (task-write-new-questions); n=12 cannot separate configurations.

## To check
- lim-dense-misses-framed-queries may be outdated: in the 2026-12-06 replay the dense channel ranks Q001 3rd
  and Q004 1st; Q003 and Q009 are outside its top 10. Review it before exp-s3-dense.
- Search p95 with reranker is 3.1 s; phase 3 targets 1.5 s.

## Open questions to settle first
- Validate dec-opencode-providers; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-ontology-schema-validation; q-review-budget; q-corpus-license; q-local-model-tool-loop.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-opencode-generation-harness,
  dec-opencode-providers, dec-two-generation-backends, dec-retrieval-first-eval, lim-sequential-ids.
