# Documentation map

- [`ROADMAP.md`](ROADMAP.md): what remains to do, as of now.
- [`components/`](components/): one short status file per component, covering what is in place and
  what remains. They are derived from the project memory (`brain/wiki/<theme>/`), which stays the
  source of truth.
  - [`corpus.md`](components/corpus.md): TEI source, editions, ingestion, identifiers.
  - [`retrieval.md`](components/retrieval.md): channels, fusion, reranking, store.
  - [`architecture.md`](components/architecture.md): service, MCP, API, interface.
  - [`generation.md`](components/generation.md): generation by the agent; local LLMs removed.
  - [`evaluation.md`](components/evaluation.md): question set, metrics, judges, monitoring.
  - [`ontology.md`](components/ontology.md): schema, extraction, validation, graph channel.

## Working on the project

The [README](../README.md), in French, is for a reader who installs the tool ([short version in English](../README.en.md)); `uv run bergson.py` keeps all it needs in
`installation/` and shares nothing with what follows. To work on the code, with `uv`, `git`, Docker, `make` and Node:

1. `make fetch-data`, `make build-index`, `make build-vectors`: corpus, index in Docker (port 6333), word vectors.
2. `make mcp`: the search server, on port 8200, shared by every Claude Code session (`make mcp-stop` ends it).
3. `BERGSON_CHAT_ENGINE=claude uv run --group mcp uvicorn src.api.main:app --port 8000`: the API and the chat.
4. `npm ci`, then `npm run dev` in `frontend/`: the page, on port 5173.

Tests: `uv run --group mcp pytest -m "not slow"`. `tests/test_indexing.py` writes in the real index: never run it on one
that serves. The archive the readers download is made by `scripts/make_archive.py`; see
[`architecture.md`](components/architecture.md#installation-by-a-reader).

## Not versioned

Two folders stay on disk but are ignored by git; their last versions remain in git history.

- `audit/`: the audit of 2026-11-30 that grounds the redesign. Documents 02 to 05 are proposals, not
  adopted decisions; the memory records them as sources (`src-audit-01` to `src-audit-05`).
- `legacy/`: the v0 chatbot documents (roadmap of sprints 0 to 15, ingestion, retrieval, API,
  interface, Docker, CI, local generation, judges, RAGAS, XML corpus audit). Code comments that cite
  `docs/legacy/...` point there. `scripts/audit_xml_corpus.py` and
  `scripts/generate_xml_audit_report.py` write their output there.
