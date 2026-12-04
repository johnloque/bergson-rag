---
id: src-user-direction-2026-12-04
type: source
title: User direction on corpus fixes and lexical resource
summary: 'Conversation of 2026-12-04: lexical resource demoted, bergson-synoptique #2 #5 #6 fixed, #3
  left unfixed, corpus to be pinned after merge.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-04
consulted_on: 2026-12-04
entities:
- brick-tei-ingestion
- stack-bge-m3
---

- BGE-M3 is pretrained, so per-token vectors of the query give graph entry points; a French lexical resource becomes a last resort (dec-semantic-proximity-layer, q-lexical-resource-license).
- Validated fixes for bergson-synoptique #2, #5, #6 (PR #7); confirmed 1888_EDIC source is the 144th edition (1970) of the Essai.
- Decided to leave #3 unfixed (dec-corpus-quotations-untagged); pinned the corpus on 039143d, which includes the #2, #5, #6 fixes (lim-unpinned-corpus-and-images); #3 also answers q-recover-footnotes and accepts lim-unmarked-notes-and-quotes.
- Validated the full-skill answer method (dec-dissect-skill).
- Validated passage nodes and IDF weighting as default graph (dec-passage-nodes-ppr), two-step neighbors (dec-neighbors-two-step), the MATTER canonicalisation protocol (dec-schema-canonicalisation-protocol), a GLiNER spike (exp-gliner-term-spotting) and evaluation priorities (dec-eval-priorities: P0, P1 in the roadmap; P2, P3 leads).
- Rejected manual annotation or canonical lists to measure extraction recall: it must be data-driven, without human bias.
- Validated occurrence-level matching instead of mean profiles and sense clustering, with date weighting (dec-semantic-proximity-layer, dec-diachronic-weighting), and multi-extractor capture-recapture for extraction recall (dec-extraction-recall-capture-recapture).
- Period handling: hard filter when a question names a work, soft date weighting for a vague period (dec-diachronic-weighting).
