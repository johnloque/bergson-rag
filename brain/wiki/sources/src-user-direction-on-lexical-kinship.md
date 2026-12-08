---
id: src-user-direction-on-lexical-kinship
type: source
title: User direction on lexical kinship
summary: 'Conversation of 2026-12-08: general kinship between words from fastText, no review of occurrences
  or links, no token table.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-08
consulted_on: 2026-12-08
entities:
- stack-fasttext
- stack-bge-m3
- brick-ontology-graph
---

- Former limit: one node per lemma, so images of light, of periphery or of ascending and descending movement could not be grouped at corpus scale and crossed with concepts; exploration felt too guided by prior ideas.
- A general French lexicon is needed: lueur and éclairer must always be related to lumière.
- The version with a dictionary, clusters and a status per occurrence was judged too intricate: no review of occurrences or of these links.
- Agreed: `proche_de` links come from fastText; no table of word positions.
- Found the propagation formula coherent and asked whether its values could be set by the user.
- Asked to record the decisions on vectors and propagation in the memory and the docs.
- Validated the starting values (50 fastText neighbours included) and the three modes. S10 is not to be started yet.
