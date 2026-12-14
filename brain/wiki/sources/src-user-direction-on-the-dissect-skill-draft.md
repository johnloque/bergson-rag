---
id: src-user-direction-on-the-dissect-skill-draft
type: source
title: User direction on the dissect skill draft
summary: 'Conversation of 2026-12-09: skill adapts to the tools present, no triage row for other authors,
  enriched with thesis practices.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-09
consulted_on: 2026-12-09
entities:
- brick-generation-harness
---


- Asked whether the skill could adapt to the tools available: yes; the skill says when a kind of tool helps, the tool's description says how.
- Agreed to drop the triage row for questions about other authors (bias towards the sans_reponse type) and to record the bias in exp-s11-agent-query-strategy.
- Asked to enrich the skill with the practices of philosophy theses, after a short survey.
- Asked to take into account a diachronic reading of the notions used: a notion read in order of publication, its shifts between works stated.
- Asked to take into account implicit filiations between authors and schools, and the background a reader needs to follow the texts.
- Approved the draft as it stands (no further bias added to exp-s11-agent-query-strategy).
- For the future documentation of retrieval tools: the agent keeps the path by which it reached each passage (concept, thesis, notion, school for graph search), and affinity statistics are shown as text and chart to characterise a term's shift between works.
- Agreed the S11 threshold as proposed (D +2 items recall@10 over A, at most 1 lost elsewhere); run planned for the next session.
