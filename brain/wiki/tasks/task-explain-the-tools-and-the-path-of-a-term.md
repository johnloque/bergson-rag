---
id: task-explain-the-tools-and-the-path-of-a-term
type: task
title: Explain the tools and the path of a term
summary: A plain description at each tool around a word, and a flow that reads from the question to the
  tool, the word asked and its results.
status: done
done_on: 2026-12-26
priority: p1
created: &id001 2026-12-26
updated: *id001
entities:
- brick-frontend
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Asked in src-user-direction-after-trying-the-chat (3, 4).

What makes the flow of "impulsion" hard to read (trace t-20261225-4b8577b5, call c5):
- the box of the tool says "Champ lexical, spécificités" and not the word it was asked about;
- the first two columns have no heading, and the boxes do not say what they are;
- "impulsion, le terme lui-même" stands among the words the tool returned, though it is the word asked;
- words are placed beside distant rows: large gaps, lines that cross.

Proposed:
- one sentence per tool and per tab (what it computes, how to read it, what it does not prove), always visible under the title in the window of a term, at hand elsewhere; one source for these texts;
- the flow told as a sentence: question of the agent, tool "on impulsion", words returned and used again, question they served, query, passage, what is kept; the word asked apart from the words returned; a heading for every column.

A mock-up on this trace is shown to the user before the code. Neighbours: task-charts-of-the-lexical-tools.

2026-12-26: the texts exist, approved by the user, in frontend/src/inquiry/tools.ts, and the guide shows them. `question` and `short` are meant to stand beside a result. Left: showing them around a word, and the flow. cooccurrence and sort_uses have no display of their own yet.

Done on 2026-12-26: dec-the-path-of-a-term-reads-as-rows. Checked in Chrome on copies of the data: "impulsion", C09, "femme" (declared link), "corps" (older trace), 390 px wide.
