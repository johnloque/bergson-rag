---
id: task-two-level-ontology-core-and-philosophy
type: task
title: Two-level ontology, core and philosophy
summary: A core media-library ontology plus a philosophy extension that describes the history of thought
  in general, not Bergson.
status: done
done_on: 2026-12-14
priority: p1
created: 2026-12-11
updated: 2026-12-14
entities:
- concept-mediatheque
- brick-ontology-graph
- ms-phase6-ontology
milestone:
- ms-phase6-ontology
---

Revises the proposal dec-ontology-v1: split its types between a core media-library level and a philosophy extension for the history of thought in general (dec-retrieval-engine-reusable-for-the-whole-media-libr).

The philosophy schema includes Problem as an entity type (from task-propose-the-ontology-schema-with-a-problem-type). Submit the schema to the user before S4 (answers q-ontology-schema-validation) and check it against the three subjects of exp-s9-graph-queries: each expressible as relations, or the gap stated.

2026-12-14: schema proposed in dec-two-level-ontology-v1-core-and-history-of-thought (second level: history of thought, not philosophy only). Left: the user's validation, then the protocol of dec-schema-canonicalisation-protocol.

2026-12-14: schema and evidence format validated by the user. Left: step 1 of dec-schema-canonicalisation-protocol, a written definition per type and relation with domain, range, one Bergson example and one counter-example (the annotation guide used by S4).

2026-12-14: definitions drafted. knowledge/schema.yaml is generic (15 types, 25 relations: level, source, definition, what it is not, domain and range; 4 open cases); knowledge/bergson/annotation_guide.yaml holds the French cues and one verbatim example and counter-example per entry (user's direction: no author in the schema). tests/test_schema.py checks both. Left: the user's review and the open cases.

2026-12-14: definitions validated by the user after four changes: Expression renamed Version (with `version_de`), Distinction gets a `mode` (nature, degree, other), Discipline examples marked as open, open cases settled (field as holder: Courant anchored in time; -isme: Doctrine plus Courant; new `fondateur_de`; no organisation membership for now). Step 1 of MATTER done; next is S4.
