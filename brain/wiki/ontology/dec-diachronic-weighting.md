---
id: dec-diachronic-weighting
type: decision
title: Diachrony through period-weighted proximity, no concept split
summary: Occurrence-level matches weighted by each occurrence's date; dated evidence on edges; no concept split.
status: active
created: &id001 2026-12-03
updated: 2026-12-04
verified: unchecked
entities:
- brick-ontology-graph
- stack-bge-m3
- concept-ppr
sources:
- src-user-direction-2026-12-03
- src-user-direction-2026-12-04
decided_on: 2026-12-03
justified_by:
- exp-bge-m3-token-vectors-probe
rejected_options:
- splitting a concept by period on measured drift (only an attested sense distinction splits, as an ordinary distinction)
- attention-based term profiles
- per-work term profiles shrunk toward the global profile (replaced on 2026-12-04 by occurrence-level matching)
---

Resolves q-diachronic-graph.

- Each edge keeps the works and dates of its evidence passages (text dates inside the two anthologies); traversal can be restricted to a period.
- Since 2026-12-04, proximity is computed between occurrences (dec-semantic-proximity-layer); each occurrence carries its text date, and matches follow the period at hand (given by the question or the starting passage). No per-work profile is needed.
- Two modes: a question naming a work or text uses a hard filter (only that work's occurrences count, `works=[...]`); a vague period ("early career", "the 1900s") uses a soft weight decreasing with the date gap, such as exp(-|gap| / tau). Anthology texts use their own dates. The kernel and tau are measured in spike S6.
- Drift between works (distance between a term's occurrence sets, dispersion) is an optional analysis for the user, never a trigger to split a concept.
