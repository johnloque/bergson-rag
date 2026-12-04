---
type: hot
updated: 2026-12-04
---

# Hot context

## Done 2026-12-02
- Memory initialised; agent-side generation (dec-agent-generation); docs rewritten at T=0 with
  rule-component-docs-in-sync enforced by hooks.

## Done 2026-12-03
- v0 docs moved to docs/legacy/; docs/audit/ and docs/legacy/ gitignored (local only, in git history).
  Code comments cite docs/legacy/...; eval/ judge tooling data left as is (calibration-set hash).
- dec-opencode-generation-harness: app users generate through OpenCode (local model or cloud subscription);
  supersedes dec-drop-local-generation (in-repo pipeline still dropped). Spike S8 added (q-local-model-tool-loop);
  q-ui-drives-agent resolved; stack-opencode, brick-generation-harness added.
- Provider terms checked: dec-opencode-providers (proposed). Allowed: local, API keys, OpenCode Go/Zen,
  ChatGPT Plus/Pro, Copilot, GLM and Kimi plans. Excluded: Claude Pro/Max and Google AI Pro/Ultra logins.
  Claude models still reachable via API key, Copilot or Zen.
- Claude Pro works with Claude Code + MCP and claude -p for personal use; a distributed app may not offer
  claude.ai login (lim-claude-subscription-not-in-opencode).
- dec-two-generation-backends (validated): OpenCode and the user's own Claude Code side by side behind one
  interface; Claude Code backend enabled for distribution only after Anthropic approves (q-claude-code-local-invocation).
- Stop hook scripts/hooks/claude_component_docs.py asks for component-doc updates at turn end.
- Ontology: dec-semantic-proximity-layer (validated) - equivalence via exprime on explicit cues, apparente_a
  between concepts (attested or suggested from BGE-M3 term profiles), proche_de between terms (lexical resource,
  agent glosses, query-time lookup_terms), antagonism (distinctions, s_oppose_a, critique) traversed as contrast.
- Term profiles = mean of BGE-M3 per-token vectors (exp-bge-m3-token-vectors-probe: senses separate, 6/6);
  attention dropped. dec-diachronic-weighting: period-weighted proximity, no concept split; q-diachronic-graph resolved.

## Done 2026-12-04
- dec-semantic-proximity-layer amended: BGE-M3 is pretrained, so query per-token vectors find graph entry
  points (lookup_terms: query-time, against precomputed term profiles and gloss vectors); a French lexical
  resource is a last resort (q-lexical-resource-license default: not needed).
- bergson-synoptique #2 (1907_EC apostrophes), #5 (1888_EDIC sourceDesc: 144th edition, 1970, of the Essai),
  #6 (untyped divs in 1900_R, 1922_DS) fixed in raw and tag; TXM bin/ not rebuilt.
- dec-corpus-quotations-untagged: #3 left unfixed, q-recover-footnotes resolved (quote marks also cover Bergson's own voices; footnote
  text missing). #1 and #4 do not affect bergson-rag (tag/src only).

## In progress
- Corpus pinned at bergson-synoptique 039143d (fixes #2, #5, #6); tests updated for the fixed sourceDesc
  and typed Le Rire chapter. Re-ingested: 2,164 paragraph and chunk ids unchanged, 16 texts changed
  (apostrophes); ingestion takes under 1 s. Re-indexing (upsert, no rebuild) running.
- Offered: draft the approval request to Anthropic.

## Next step
- Phase 0 spikes: S5 MCP (exp-s5-mcp), S7 eval tool (exp-s7-eval-tool), S8 OpenCode + local model.
- Quick wins: task-fix-q011, task-remove-local-generation.

## Open questions to settle first
- Validate dec-opencode-providers; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-ontology-schema-validation; q-review-budget; q-corpus-license; q-local-model-tool-loop.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-opencode-generation-harness,
  dec-opencode-providers, dec-two-generation-backends, dec-retrieval-first-eval, lim-sequential-ids.
