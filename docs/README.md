# Documentation map

- [`ROADMAP.md`](ROADMAP.md): the redesign phases from T = 0 (2026-12-02).
- [`components/`](components/): one short status file per component, covering what is in place and
  what remains. They are derived from the project memory (`brain/wiki/<theme>/`), which stays the
  source of truth.
  - [`corpus.md`](components/corpus.md): TEI source, editions, ingestion, identifiers.
  - [`retrieval.md`](components/retrieval.md): channels, fusion, reranking, store.
  - [`architecture.md`](components/architecture.md): service, MCP, API, interface.
  - [`generation.md`](components/generation.md): generation by the agent, removal of local LLMs.
  - [`evaluation.md`](components/evaluation.md): question set, metrics, judges, monitoring.
  - [`ontology.md`](components/ontology.md): schema, extraction, validation, graph channel.

## Not versioned

Two folders stay on disk but are ignored by git; their last versions remain in git history.

- `audit/`: the audit of 2026-11-30 that grounds the redesign. Documents 02 to 05 are proposals, not
  adopted decisions; the memory records them as sources (`src-audit-01` to `src-audit-05`).
- `legacy/`: the v0 chatbot documents (roadmap of sprints 0 to 15, ingestion, retrieval, API,
  interface, Docker, CI, local generation, judges, RAGAS, XML corpus audit). Code comments that cite
  `docs/legacy/...` point there. `scripts/audit_xml_corpus.py` and
  `scripts/generate_xml_audit_report.py` write their output there.
