---
id: dec-diachronic-weighting
type: decision
title: Diachrony through period-weighted proximity, no concept split
summary: Term profiles per work or text, shrunk toward the global profile; proximity weights computed
  per period at traversal; dated evidence on edges.
status: active
created: &id001 2026-12-03
updated: *id001
verified: unchecked
entities:
- brick-ontology-graph
- stack-bge-m3
- concept-ppr
sources:
- src-user-direction-2026-12-03
decided_on: 2026-12-03
justified_by:
- exp-bge-m3-token-vectors-probe
rejected_options:
- splitting a concept by period on measured drift (only an attested sense distinction splits, as an ordinary distinction)
- attention-based term profiles
---

Resolves q-diachronic-graph.

- Each edge keeps the works and dates of its evidence passages (text dates inside the two anthologies); traversal can be restricted to a period.
- Term profiles are computed per work, or per text in anthologies, from BGE-M3 occurrence vectors; a profile with few occurrences is shrunk toward the term's global profile in proportion to its count.
- Weights of suggested proximity edges are computed at traversal from the profiles of the period at hand (given by the question or the starting passage).
- Drift between periods (profile distance, change of nearest neighbours) is a reading signal for the user, never a trigger to split a concept.
