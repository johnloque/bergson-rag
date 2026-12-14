---
id: src-user-direction-on-simplifying-the-dissect-skill
type: source
title: User direction on simplifying the dissect skill
summary: 'Conversation of 2026-12-11: one pass of sub-questions, philosophical reading practices kept,
  no author named; non-regression run of D.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-11
consulted_on: 2026-12-11
entities:
- brick-generation-harness
- stack-claude-code
---

- After the S11 report (D passes, C does as well), the user asked with which instructions C was run.
- Decided to cut the dissect skill's step of repeated searches down to one pass of sub-questions, keeping its wording as good practice in the history of philosophy.
- Asked that the skill take this morning's decisions into account, notably that its wording not be specific to Bergson (dec-retrieval-engine-reusable-for-the-whole-media-libr).
- Asked for a non-regression run of D with the simplified skill.
- After E matched D but not C, asked why, then whether dissect should be split into several skills to isolate retrieval; Claude advised two explicit phases inside one skill instead (no second consumer yet), without a decision from the user.
- Asked to run both proposed variants: v2 without the answer (F), and v2 ranking by relevance alone with the passage list written before the answer (G).
