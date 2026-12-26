---
id: dec-the-path-of-a-term-reads-as-rows
type: decision
title: The path of a term reads as rows, each a small tree
summary: One row per later call, headings that make a sentence, the word asked apart from the words
  returned; a hover dims the other branches of its row.
status: active
created: &id001 2026-12-26
updated: *id001
decided_on: *id001
verified: partial
verified_on: *id001
entities:
- brick-frontend
- brick-http-api
- ms-phase8-interface
sources:
- src-user-direction-after-trying-the-chat
rejected_options:
- one graph of eight columns for the whole path, with a word drawn once and lines across the rows
- rows without the lines nor the dimming on hover
- sorting the uses on request in the interface
---

## Context

The single graph of "impulsion" had empty headings, crossing lines and the word asked among the words returned. Mock-up approved by the user on 2026-12-26 (data/harness/parcours-maquette.html, out of git), on one condition: keep the tree and the dimming of the other branches on hover, inside each row.

## Choice

- First the tools asked: question, tool, word, what it returned. Then one row per later search or reading: what comes back, the question, the call, the passages, what the agent kept. A word that comes back three times is written three times.
- Lines stay: solid for recorded, dashed for declared by the agent (also said in words), dotted for a mere return.
- Calls none of whose passages is cited are folded, with their number. On a narrow screen a row is a card read downwards, its side line keeping the same three styles.
- Every tab opens on the question its tool answers and one sentence, the rest on a click, all from frontend/src/inquiry/tools.ts; the example stays in the guide.
- cooccurrence: tab "Associations", computed on request (0.2 s, `GET /lexicon/associations`), since no trace had kept its answers. sort_uses: tab "Types d'emploi", only when the agent sorted, the clearness of the cut given first; computing it needs a model and up to 25 s.
- The folding and the associations on request were proposed in the plan; the user approved the whole without answering on them.

## Consequences

- `flowOf` gives rows of nodes and links; layout.ts is gone, the boxes are placed by the page and the lines drawn between them.
- A returned word is often a common one ("avant", "vie"): the display says that a return proves nothing. It does not filter them.
- Charts stay in task-charts-of-the-lexical-tools.
