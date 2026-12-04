# Architecture: service, MCP, API, interface

Status as of 2026-12-03. Derived from `brain/wiki/architecture/`; the memory is the source of truth.

## Direction

An agent with its own harness does the generation and interpretation. Bergson-RAG becomes a local
retrieval service that needs no LLM and exposes the corpus through MCP. Corpus excerpts may reach the
hosted agent, including for relation extraction.

Two kinds of client:

- **Claude Code** (or another MCP client) connects directly to the MCP server;
- **the web interface**, a low-priority client, drives one of two generation backends that call the
  same MCP tools: an **OpenCode** headless server (local model or cloud provider) or the user's own
  **Claude Code** run headless.

## In place

- **HTTP API.** FastAPI (`src/api/`): retrieval, neighbors and conversation history.
- **Persistence.** SQLite (SQLModel): conversations, turns, retrieved chunks (`src/api/models.py`).
- **Web interface.** React 19, Vite, Tailwind 4, TanStack Query (`frontend/`): search with filters by
  work and date, a chunk rail, a chunk detail view with its neighbors, curation, conversation history.
- **Native ML service** for the embedders and the reranker (`src/ml_service/`).
- **Docker Compose stack**: Qdrant, API, frontend.
- **CI**: ruff, fast pytest, oxlint, vitest, build.
- **No MCP code yet.**

The routes, tables, screens and services tied to local generation and LLM judges were removed on
2026-12-04 (see `generation.md`). Tables `generations`, `evaluations` and `chunk_judgments` stay in an
existing dev database, unread.

## Known limitations

- **`POST /retrieve` creates a conversation turn before searching.** No side-effect-free search exists
  for an MCP tool.
- **Turns store no text.** It is re-read from Qdrant, so a re-index that changes chunk ids breaks the
  history.
- **Configuration is scattered** across module constants and environment variables. `QDRANT_URL` is
  hard-coded in `scripts/build_index.py`.

Positive point: the business functions (search, rerank, neighbors) can already be called without
FastAPI.

## To implement (proposed)

- **Phase 3, retrieval service.**
  - A package with no FastAPI and no conversation SQLite.
  - It is the only process that writes the index.
  - Local HTTP API: `/v1/search`, `/v1/read_span`, `/v1/neighbors`, `/v1/works`.
  - The existing API delegates to it, so the interface does not change.
  - Configuration centralised in one file.
- **Phase 4, MCP server.**
  - Tools: `search`, `read_span`, `neighbors`, `list_works`. `neighbors` works in two steps (decided on
    2026-12-04): relation types with counts first, then quotes for the types the agent picks (`types`).
  - Stdio first; Claude Code is the primary client.
  - Bounded results (k ≤ 10, spans ≤ 80 words), each with a ready-to-use citation string.
  - Every call traced in SQLite (`tool_calls`, latency per stage), with optional OpenTelemetry spans
    and no external export.
- **Phase 8, interface (low priority).**
  - `GET /works` replaces `lib/works.ts`.
  - Display spans and the channel each result comes from.
  - Screens `/graph` (Cytoscape.js candidate), `/review` and `/monitoring`.
  - Generation through a backend interface with two adapters, OpenCode (HTTP API and SDK) and
    Claude Code (`claude -p`, streamed JSON): provider choice, streaming, citations; permissions limited
    to the Bergson MCP tools.

## Open questions

Is ChatGPT a client worth supporting (it likely needs an HTTPS tunnel)? Which hardware is available for the local
embedders and reranker, and for a local model behind OpenCode? Should the SQLite history be migrated to the new ids or reset?
