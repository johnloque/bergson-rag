---
type: project
name: Bergson-RAG
goal: Test bench for a local, LLM-free retrieval engine over Bergson's works (hybrid search, passage-anchored
  ontology), exposed through MCP to an agent such as Claude Code that handles generation.
updated: 2026-12-02
---

# Bergson-RAG

Test bench for a local, LLM-free retrieval engine over Bergson's works (hybrid search, passage-anchored ontology), exposed through MCP to an agent such as Claude Code that handles generation.

## Stack and conventions

- Direction (2026-12-02): the service does retrieval only, with no LLM; an agent such as Claude Code generates and
  interprets through MCP (dec-agent-generation). App users generate through OpenCode (local model or cloud
  provider) or their own Claude Code (dec-opencode-generation-harness, dec-two-generation-backends); no LLM code in the repo. The audit documents (src-audit-01..05)
  are proposals: their plan is the milestone list in ROADMAP.md, phases 0 to 9.
- Current capabilities and planned ones: `wiki/registries/bricks.md`; tools and versions: `stack-items.md`.
- The v0 roadmap (docs/legacy/ROADMAP.md) is superseded by docs/ROADMAP.md: see src-legacy-roadmap for what still holds.
- Conventions: rule-pr-workflow, rule-measured-experiments, rule-fast-tests-no-processed-data.
