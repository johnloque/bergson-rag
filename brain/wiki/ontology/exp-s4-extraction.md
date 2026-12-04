---
id: exp-s4-extraction
type: experiment
title: 'Spike S4: entity and relation extraction'
summary: Auto-acceptance rate and precision of extraction by the agent (and optionally a larger local model).
status: planned
created: &id001 2026-12-02
updated: 2026-12-04
verified: partial
verified_on: *id001
entities:
- brick-ontology-graph
- stack-claude-code
- concept-graduated-validation
sources:
- src-audit-03-refactoring-plan
- src-user-direction-2026-12-02
- src-user-direction-2026-12-04
tests:
- dec-graduated-validation
- stack-claude-code
---

40 passages from 5+ works including the traps of audit 02 §7; the user reviews 100%. Success: valid JSON >= 98%, auto precision >= 0.90, auto rate >= 40%, correct polarity on ES p. 117.

Since 2026-12-03 also measures equivalences on explicit cues and attested apparente_a relations (dec-semantic-proximity-layer).

Since 2026-12-04 also estimates recall by multi-extractor capture-recapture, without human annotation (dec-extraction-recall-capture-recapture).
