---
id: dec-schema-canonicalisation-protocol
type: decision
title: MATTER cycle to canonicalise the relation schema
summary: Defined closed schema, open extraction mapped by embedding shortlist plus definitions, kappa
  and confusion matrix, revise until stable.
status: active
decided_on: 2026-12-04
created: &id001 2026-12-04
updated: 2026-12-28
verified: unchecked
entities:
- brick-ontology-graph
- concept-attested-relation
sources:
- src-user-direction-2026-12-04
- src-pustejovsky-and-stubbs-2012-matter
- src-zhang2024edc
- src-guarino2002ontoclean
rejected_options:
- open relation labels kept without canonicalisation
---

Answers the method part of q-ontology-schema-validation. MATTER cycle (src-pustejovsky-and-stubbs-2012-matter):

1. Closed schema: each relation of dec-ontology-v1 gets a written definition, domain and range node types, one example and one counter-example.
2. Open extraction with free labels, mapped to the schema by an embedding shortlist of 3 types plus a decision against the definitions (src-zhang2024edc); unmapped labels go to an `other` bucket.
3. Two independent classifications of the same sample (about 100 relations): Cohen's kappa and confusion matrix.
4. Revise: merge or redefine confused pairs, rewrite definitions with kappa below 0.6, promote a frequent `other` cluster to a type; repeat until stable.
5. Concept taxonomy checked with OntoClean meta-properties (src-guarino2002ontoclean).

2026-12-14: the schema of step 1 is now dec-two-level-ontology-v1-core-and-history-of-thought (dec-ontology-v1 abandoned).

2026-12-14: step 1 drafted: generic definitions in knowledge/schema.yaml, cues and examples per corpus in knowledge/<corpus>/annotation_guide.yaml; together the annotation guide of S4. Awaits the user's review.

2026-12-14: step 1 validated by the user (definitions and Bergson guide, with four changes); next, steps 2-4 inside S4.

2026-12-16: schema v2 (dec-ontology-v2-terms-and-affinity) restarts step 1: its definitions are a draft until the user has read them.

2026-12-28: schema v2 validated by the user as it stands. Steps 2 to 5 served the graph of the whole corpus: no longer planned.
