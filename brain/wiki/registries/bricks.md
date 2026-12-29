---
type: registry
entity_type: brick
entities:
- id: brick-tei-ingestion
  name: TEI ingestion
  summary: Parses the 8 TEI P5 works into work/section/paragraph chunks and resolves pages, including unnumbered
    ones.
  status: operational
  code_paths:
  - src/ingestion/
- id: brick-work-metadata
  name: Work metadata table
  summary: Titles and years of works and anthology texts (src/works.py), hand-mirrored in frontend/src/lib/works.ts.
  status: operational
  code_paths:
  - src/works.py
  - frontend/src/lib/works.ts
- id: brick-sparse-bm25
  name: Sparse BM25 channel
  summary: BM25 sparse vectors on French Snowball stems, IDF modifier in Qdrant.
  status: operational
  code_paths:
  - src/indexing/
  - src/retrieval/hybrid.py
  implemented_by:
  - stack-snowballstemmer
  - stack-fastembed
  - stack-qdrant-client
- id: brick-dense-retrieval
  name: Dense channel
  summary: BGE-M3 dense embeddings searched in Qdrant.
  status: operational
  code_paths:
  - src/indexing/embeddings.py
  - src/retrieval/hybrid.py
  implemented_by:
  - stack-bge-m3
  - stack-sentence-transformers
  - stack-qdrant-client
- id: brick-hybrid-fusion
  name: Hybrid RRF fusion
  summary: RRF (k=1) fusion of dense and sparse prefetches in Qdrant with a deterministic chunk_id tie-break.
  status: operational
  code_paths:
  - src/retrieval/hybrid.py
  implemented_by:
  - stack-qdrant
  - stack-qdrant-client
  depends_on:
  - brick-sparse-bm25
  - brick-dense-retrieval
- id: brick-retrieval-filters
  name: Retrieval filters
  summary: Filters by work and by date (publication mode native in Qdrant, text mode post-filtered).
  status: operational
  code_paths:
  - src/retrieval/filtering.py
  depends_on:
  - brick-hybrid-fusion
  - brick-work-metadata
- id: brick-reranking
  name: Cross-encoder reranking
  summary: bge-reranker-v2-m3 rescoring of 15 candidates after fusion.
  status: operational
  code_paths:
  - src/retrieval/reranking.py
  implemented_by:
  - stack-bge-reranker
  - stack-sentence-transformers
- id: brick-citation-guardrails
  name: Citation guardrails
  summary: Deterministic checks of cited ids, fabricated titles and title/year mismatches.
  status: operational
  code_paths:
  - src/generation/guardrail.py
- id: brick-http-api
  name: HTTP API
  summary: 'FastAPI app: chat, list of conversations, traces of the inquiries, lexical analyses and figures of use, read only. No search.'
  status: operational
  code_paths:
  - src/api/
  implemented_by:
  - stack-fastapi
- id: brick-conversation-persistence
  name: Conversation persistence
  summary: SQLite conversations and chat messages; the tables of removed features stay on disk, unread.
  status: operational
  code_paths:
  - src/api/models.py
  implemented_by:
  - stack-sqlmodel
- id: brick-frontend
  name: Web interface
  summary: 'React UI: chat with the agent, display of an inquiry, guide to the tools, sources, page of use.'
  status: operational
  code_paths:
  - frontend/
  implemented_by:
  - stack-react
  - stack-vite
  - stack-tailwind
  - stack-tanstack-query
  depends_on:
  - brick-http-api
- id: brick-ml-service
  name: Native ML service
  summary: Standalone native process serving embedders and reranker (MPS); the API calls it over HTTP.
  status: operational
  code_paths:
  - src/ml_service/
- id: brick-prompt-versioning
  name: Prompt versioning
  summary: Jinja2 prompts with YAML headers, hashed; prompts_used persisted per generation.
  status: operational
  code_paths:
  - src/prompts/
  - prompts/
- id: brick-retrieval-metrics
  name: Retrieval metrics
  summary: 'Offline replay of 40 typed questions: recall@k and MRR on central passages, graded nDCG@10, work coverage, abstention, paired tests; no LLM judge.'
  status: operational
  code_paths:
  - eval/scripts/metrics.py
  - eval/scripts/run_replay.py
  - eval/scripts/stats.py
  - eval/scripts/replay_store.py
  - eval/scripts/question_set.py
  - eval/questions.yaml
- id: brick-judge-calibration
  name: Judge calibration tooling
  summary: Calibration set, judge baselines, freezing and prompt-variant comparison; removed 2026-12-04, kept in git history.
  status: retired
  depends_on:
  - brick-faithfulness-judge
- id: brick-local-generation
  name: Local generation
  summary: Cited synthesis by a local Mistral via Ollama with hosted fallback. Dropped 2026-12-02; code removed 2026-12-04.
  status: retired
  implemented_by:
  - stack-ollama
  - stack-mistral-7b
  - stack-mistral-api
  - stack-litellm
- id: brick-chunk-judge
  name: Local chunk judge
  summary: On-demand LLM label and justification of a chunk's relevance (mistral-nemo). Code removed 2026-12-04.
  status: retired
  implemented_by:
  - stack-mistral-nemo
  - stack-ollama
- id: brick-faithfulness-judge
  name: Local faithfulness judge
  summary: Claim segmentation plus per-claim NLI by local Mistral through RAGAS. Code removed 2026-12-04.
  status: retired
  implemented_by:
  - stack-ragas
  - stack-langchain-community
  - stack-ollama
  - stack-mistral-7b
- id: brick-retrieval-service
  name: Retrieval service
  summary: Store protocol and side-effect-free search, read_span, neighbors, works; no FastAPI or conversation SQLite.
  status: planned
  depends_on:
  - brick-hybrid-fusion
  - brick-reranking
  - brick-stable-passage-ids
- id: brick-mcp-server
  name: MCP server
  summary: MCP tools over the retrieval engine; search, read_span, uses_by_work, cooccurrence, lexical_field, sort_uses and write_trace served.
  status: in_progress
  code_paths:
  - src/mcp_server/
  implemented_by:
  - stack-mcp-python-sdk
  depends_on:
  - brick-retrieval-service
- id: brick-stable-passage-ids
  name: Stable passage ids
  summary: Readable passage id plus content hash and id history, resisting corpus corrections.
  status: operational
  code_paths:
  - src/ids.py
  - scripts/build_id_history.py
  - scripts/migrate_ids.py
  depends_on:
  - brick-tei-ingestion
- id: brick-citation-verification
  name: Citation verification
  summary: 'Judge-free checks: cited id returned, quote verbatim after normalisation, page consistent.'
  status: planned
  depends_on:
  - brick-stable-passage-ids
- id: brick-call-tracing
  name: Call tracing
  summary: Calls logged in the reasoning traces (JSON) and an optional JSONL log; metrics to come, SQLite later.
  status: in_progress
  depends_on:
  - brick-retrieval-service
- id: brick-ontology-graph
  name: Ontology graph
  summary: Closed list of relations in knowledge/schema.yaml, which write_trace checks. No graph of the whole corpus.
  status: operational
  depends_on:
  - brick-stable-passage-ids
- id: brick-graph-channel
  name: Graph channel (associate)
  summary: PPR over validated relations returning evidence passages, optionally fused with search. Retired
    2026-12-17 (dec-query-time-reasoning-graph).
  status: retired
  depends_on:
  - brick-ontology-graph
  - brick-retrieval-service
- id: brick-generation-harness
  name: Generation harness
  summary: App backends for generation, OpenCode (any allowed provider) or the user's own Claude Code; tools limited to the MCP server.
  status: planned
  depends_on:
  - brick-mcp-server
---

Declared bricks. Add entries with `.hooks/new.py entity brick`.
