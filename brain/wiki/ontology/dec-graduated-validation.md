---
id: dec-graduated-validation
type: decision
title: Graduated validation of extracted relations
summary: 'Abandoned with the graph of the whole corpus: auto status only with verbatim quote, typed ends, unique entities, explicit cue, self-consistency.'
status: abandoned
created: &id001 2026-12-02
updated: 2026-12-28
verified: partial
verified_on: *id001
entities:
- brick-ontology-graph
- concept-graduated-validation
- concept-attested-relation
sources:
- src-audit-02-ontology-proposal
rejected_options:
- accept every extracted relation
- review everything by hand
---

Ambiguous cases go to a review queue in batches of 20 sorted by impact; random audit with Wilson bounds; fixes as declarative patches. Polarity traps (ES p. 117) must reach review.

2026-12-16: no review queue and no sample audit by the user (dec-no-more-line-by-line-review-by-the-user). The automatic conditions stay; what fails them is suggested, not queued.

2026-12-28: abandoned by the user. It served a graph of the whole corpus, dropped on 2026-12-17 (dec-query-time-reasoning-graph).
