---
type: registry
entity_type: milestone
entities:
- id: ms-phase0-spikes
  name: 'Phase 0: feasibility spikes'
  summary: 'Spikes on exp/ branches, each with a verdict note and numbers. Left: S2, S3, and S8 (OpenCode, waits for
    q-hardware).'
  status: in_progress
  success_criterion: Eight spike notes and a store decision record; S1 capped at 3 days.
  effort_days: 6-9
- id: ms-phase1-eval-baseline
  name: 'Phase 1: evaluation baseline'
  summary: Question set in YAML, graded judgments on a pooled top 10, replay script and baseline of 4
    configs.
  status: in_progress
  success_criterion: At least 30 questions; deterministic replay under 5 min with no network.
  effort_days: 3-4
  depends_on:
  - ms-phase0-spikes
  delivers:
  - brick-retrieval-metrics
- id: ms-phase2-stable-corpus
  name: 'Phase 2: corpus as source of truth'
  summary: Pinned corpus, Markdown/YAML export, stable passage ids with id history, rebuildable index.
  status: reached
  success_criterion: Two rebuilds give identical ids and hashes; replay delta recall@10 = 0 +/- 1 item;
    rebuild time measured.
  effort_days: 4-6
  delivers:
  - brick-stable-passage-ids
- id: ms-phase3-retrieval-service
  name: 'Phase 3: retrieval service and Store'
  summary: Pure search package behind a Store protocol; the existing API delegates to it; config centralised.
  status: upcoming
  success_criterion: Replay delta 0 +/- 1; UI unchanged; tests green; search p95 under 1.5 s with reranker.
  effort_days: 4-6
  depends_on:
  - ms-phase2-stable-corpus
  delivers:
  - brick-retrieval-service
- id: ms-phase4-mcp-server
  name: 'Phase 4: MCP server and tracing'
  summary: 'MCP tools, every call traced. Served: search, read_span, uses_by_work, cooccurrence, write_trace. Left: trace metrics,
    server over the phase 3 service.'
  status: in_progress
  success_criterion: Claude Code calls the tools and cites returned passage ids; MCP replay matches direct
    ranking; 100% calls traced.
  effort_days: 3-4
  depends_on:
  - ms-phase3-retrieval-service
  delivers:
  - brick-mcp-server
  - brick-call-tracing
- id: ms-phase5-text-retrieval
  name: 'Phase 5: text retrieval improvements'
  summary: Spans, BM25 variant and exact phrase, embedder, reranker cut, diversification, abstention,
    filters.
  status: upcoming
  success_criterion: +2 items recall@10 or +0.05 nDCG@10 on targeted types, at most 1 item lost elsewhere,
    p95 in target.
  effort_days: 4-8
  depends_on:
  - ms-phase4-mcp-server
- id: ms-phase6-ontology
  name: 'Phase 6: terms and schema'
  summary: 'Schema v2 and expressions in place. Left: Termes from salient nouns, matching both at query time, rule
    for attested lines.'
  status: in_progress
  success_criterion: No relation without verbatim quote; attested lines found by two independent runs;
    no loss on the lines already reviewed.
  depends_on:
  - ms-phase2-stable-corpus
  - ms-phase0-spikes
  delivers:
  - brick-ontology-graph
- id: ms-phase7-graph-channel
  name: 'Phase 7: graph channel'
  summary: 'associate tool: PPR over auto and validated relations, returns evidence passages. Dropped 2026-12-17
    (dec-query-time-reasoning-graph).'
  status: dropped
  success_criterion: +2 of 12 items on work coverage@10 and recall@10 for relational and multi-work questions,
    no loss elsewhere.
  effort_days: 4-6
  depends_on:
  - ms-phase6-ontology
  delivers:
  - brick-graph-channel
- id: ms-phase8-interface
  name: 'Phase 8: interface enrichment'
  summary: Graphical display of the traces, works, spans and channels; monitoring; generation through OpenCode or the user's
    Claude Code. Low priority.
  status: upcoming
  success_criterion: The graphical display of the traces succeeds (user, 2026-12-18); existing tests green.
  effort_days: 5-8
  depends_on:
  - ms-phase4-mcp-server
  - ms-phase7-agent-harness
  delivers:
  - brick-frontend
  - brick-generation-harness
- id: ms-phase9-local-llm-cleanup
  name: 'Phase 9: local LLM removal and cleanup'
  summary: Remove the in-repo local generation pipeline and judge calibration, drop RAGAS/LangChain/LiteLLM,
    update docs.
  status: reached
  success_criterion: uv sync pulls no ragas, langchain or litellm; CI faster; replay unchanged.
  effort_days: 2-3
- id: ms-phase7-agent-harness
  name: 'Phase 7: agent harness'
  summary: 'Typology, trace, dissect v4, uses_by_work, cooccurrence and lexical_field in place. Left: sort_uses, then comparison with
    dissect v3 and beta data.'
  status: in_progress
  success_criterion: 'To set with the user before the run. Proposed: on a few complex questions, the user prefers the
    trace and answer to the dissect skill alone, blind; every textual link has its quote.'
---

Declared milestones. Add entries with `.hooks/new.py entity milestone`.
