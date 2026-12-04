---
type: hot
updated: 2026-12-04
---

# Hot context

## Done 2026-12-02/03
- Memory initialised; docs rewritten at T=0; v0 docs in docs/legacy/ (gitignored).
- dec-opencode-generation-harness (app generates through OpenCode), dec-two-generation-backends (OpenCode and
  the user's Claude Code behind one interface; Claude Code backend distributed only after Anthropic approves),
  dec-opencode-providers (proposed), lim-claude-subscription-not-in-opencode.
- Ontology: dec-semantic-proximity-layer, dec-diachronic-weighting, exp-bge-m3-token-vectors-probe (6/6).

## Done 2026-12-04
- dec-semantic-proximity-layer amended (query per-token vectors find graph entry points).
- Corpus pinned at bergson-synoptique 039143d (#2, #5, #6 fixed); re-indexed, 2,164 ids unchanged.
- 64 literature source notes; validated from the literature: dec-passage-nodes-ppr, dec-neighbors-two-step,
  dec-schema-canonicalisation-protocol, exp-gliner-term-spotting, dec-eval-priorities.
- Three local branches, committed, not pushed, no PR yet:
  - fix/hot-staleness-git: the HOT.md staleness hooks count files changed in git since HOT.md's last commit
    (mtimes moved on every merge or branch switch). Not yet copied into .claude/skills/engramm/scripts/.
  - fix/q011-gold-row: task-fix-q011 done (Q011 answer quoted, 12 rows of 10 fields).
  - chore/remove-local-llm: task-remove-local-generation done, user chose the full removal: /generate,
    /evaluate, /judge-chunk and their tables (kept unread in the dev DB), src/generation except guardrail.py,
    prompts, judge calibration and RAGAS scripts, Ollama service, LLM dependencies, generation UI.
    Confidence tier moved to src/retrieval/confidence.py. brick-judge-calibration retired.

## In progress
- chore/remove-local-llm: docs layer (README, component docs, CONTRIBUTING, Dockerfile without git) not
  committed yet; API image build being checked.
- One unidentified flaky frontend test (1 failure in 10 runs).
- Offered: draft the approval request to Anthropic.

## Next step
- Open the three PRs; then Phase 0 spikes: S5 MCP (exp-s5-mcp), S7 eval tool (exp-s7-eval-tool), S8 OpenCode.
- ms-phase9-local-llm-cleanup: its success criterion now looks met; its status is the user's call.

## Open questions to settle first
- q-archive-judge-calibration and dec-archive-judge-calibration: tooling deleted rather than archived; to
  close or supersede with the user.
- Validate dec-opencode-providers; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-ontology-schema-validation; q-review-budget; q-corpus-license; q-local-model-tool-loop.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-opencode-generation-harness,
  dec-opencode-providers, dec-two-generation-backends, dec-retrieval-first-eval, lim-sequential-ids.
