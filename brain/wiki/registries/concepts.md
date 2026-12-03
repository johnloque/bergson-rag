---
type: registry
entity_type: concept
entities:
- id: concept-passage
  name: Passage
  summary: Stable unit of the corpus (a paragraph) that anchors citations and every ontology assertion.
  status: active
  aliases:
  - chunk
  - paragraph
  used_by:
  - brick-tei-ingestion
  - brick-stable-passage-ids
  defined_in:
  - src-audit-03-refactoring-plan
- id: concept-citable-span
  name: Citable span
  summary: Short excerpt (sentence or 40-80 words) of a passage with offsets, returned instead of the whole paragraph.
  status: active
  aliases:
  - span
  used_by:
  - brick-retrieval-service
  - brick-citation-verification
  defined_in:
  - src-audit-01-codebase-audit
- id: concept-attested-relation
  name: Attested vs suggested relation
  summary: Attested relations carry a verbatim excerpt and may serve as evidence; suggested ones only guide exploration.
  status: active
  aliases:
  - suggested relation
  used_by:
  - brick-ontology-graph
  defined_in:
  - src-audit-02-ontology-proposal
- id: concept-graduated-validation
  name: Graduated validation
  summary: Schema validation, automatic acceptance rules, review queue, sample audit, evidence-only use.
  status: active
  used_by:
  - brick-ontology-graph
  defined_in:
  - src-audit-02-ontology-proposal
- id: concept-ppr
  name: Personalized PageRank
  summary: Graph propagation seeded by query entities (HippoRAG style), used by the graph channel.
  status: active
  aliases:
  - PPR
  - HippoRAG
  used_by:
  - brick-graph-channel
  defined_in:
  - src-audit-03-refactoring-plan
- id: concept-config-hash
  name: Config hash
  summary: Hash of models, revisions, k, prompts and schema version identifying a replayed configuration.
  status: active
  used_by:
  - brick-retrieval-metrics
  - brick-call-tracing
  defined_in:
  - src-audit-04-evaluation-monitoring
- id: concept-question-set
  name: Question set
  summary: Gold questions with expected passages, typed by question class, replayed after every change.
  status: active
  aliases:
  - gold dataset
  used_by:
  - brick-retrieval-metrics
  defined_in:
  - src-audit-04-evaluation-monitoring
- id: concept-mediatheque
  name: Personal media library
  summary: 'Long-term target: one retrieval engine over several sources; Bergson-RAG is its test bench.'
  status: active
  aliases:
  - médiathèque
  defined_in:
  - src-audit-03-refactoring-plan
---

Declared concepts. Add entries with `.hooks/new.py entity concept`.
