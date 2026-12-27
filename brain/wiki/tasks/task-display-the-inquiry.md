---
id: task-display-the-inquiry
type: task
title: Display the inquiry
summary: Answer and question tree first; path of a passage and analyses of a term on click, after the
  mock-up approved on C09.
status: done
done_on: 2026-12-27
priority: p1
created: &id001 2026-12-24
updated: 2026-12-27
entities:
- brick-frontend
- stack-react-markdown
- stack-interface-fonts
- brick-call-tracing
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Agreed with the user on 2026-12-24; needs task-record-the-whole-inquiry-in-the-trace, except for the mock-up. Moved ahead of the rest of phase 8.

1. Path of a passage, opened from a quote of the answer: why it is there.
2. Question tree as a folding outline: hypothesis, searches, report, answer, passages; questions born of a reading marked.
3. Graph of the terms, asked for by the user: how the terms of a question bounce to other terms (lexical_field) and reach a passage. Proposed: columns from left to right (terms of the question, words returned, queries, passages, use in the answer), only the words used shown at first, the others folded; full line for a link declared and checked, dotted for a guessed one.
4. Journal of the calls and of the passages set aside, folded.

First a stand-alone HTML mock-up on C09 (t-20261224-ac11aa02), with links guessed and marked as such. Test path: fictif, "conventionnel" (lexical_field, concept), the query of q12, bergson_1922_DS_s7_p14 (first of its search), first consequence of the answer.

First mock-up judged very encouraging by the user on 2026-12-24, but too crowded (data/harness/C09-v6-maquette.html, out of git since it holds passages). Asked for the second one (C09-v6-maquette-2.html), which replaces the layout above:

- At first, only the final answer, and the question tree under it.
- A click on a cited passage opens its path in the tree in another space.
- The terms of the answer that led to a bounce can be clicked too, and open their analyses (specificities, flow of the bounces).
- In the flow, one kind of information per column. Every step names what makes it, a tool or the reasoning of the agent: term to word, term to passage, query to passage, passage to its use in the answer.

Second mock-up judged clearly better on 2026-12-24. Asked for the third one (C09-v6-maquette-3.html):

- One flow for a term, whatever the tool; hovering tells the paths apart. No bubble for "the agent writes", no column for the place in the answer: a path ends on what the agent reports.
- Queries with no passage cited in the answer stand in the flow, set apart, with the question they serve and what became of their passages.
- Specificities: expressions first, then every word, sorted by absolute frequency or by over-representation. Neighbours: 20 at once.
- What the answer quotes is in yellow both in the passage and in the answer.
- Corrected by the user on the third one: the bubble of the agent stays, only the words "agent writes" go (its content is enough). Same in the path of a passage.
- The window of a term and the question tree link to each other: each query shows its question, and the tree names the terms behind a search. Calls made without a trace_id have no question to link to.
- uses_by_work gives counts and also leads (passages where the term is most frequent, with a few words): the flow starts from a lead.
- Corrected again: no bubble that repeats the word next to it. Between a word and a query, the bubble holds the question the query answers. The flow opens on the question under which the tool was called, not on what the tool is for.

Third mock-up approved by the user on 2026-12-24: data/harness/C09-v6-maquette-3.html is the reference for the frontend. The dotted links go once the trace holds what task-record-the-whole-inquiry-in-the-trace adds.

2026-12-24, plan agreed with the user, then built on the branch feat/display-inquiry:

- API, read only, no LLM: `/traces`, `/traces/{id}` (the trace as stored; apart, what is computed), `/traces/{id}/passages/{pid}`.
- Pages `/enquetes` and `/enquetes/:id`, what is open kept in the address; components in frontend/src/inquiry/ (dec-standalone-graph-component).
- Three kinds of lines: recorded, declared by the agent, returned then taken up (noticed, never a cause). A lead opened by a later read_span is noticed too, by its passage id.
- Without a final page, nothing is said to be uncited: the trace does not tell.
- Checked on the 15 local traces: all open; the 27 passages cited in three final pages each have a whole path to the answer.
- On the v7 trace, "fictif" leads nowhere (no word said again) and "temps réel" to five questions: poorer on "fictif" than the mock-up, whose links were guessed.

Success criterion, agreed: the tests (a path or the mention of what lacks; no link without a field or a computation that is named), then the user, on C09 and unaided, finds why a passage is there, where a query comes from and what stays uncertain, without the JSON and with no misleading link. This second part is still to be judged.

Waits: map of sort_uses, tree of the groups (task-charts-of-the-lexical-tools), journal of the calls.

2026-12-24, after the user's first look: the functions are found good, the look ugly and dated (white panels above all). Then:

- Look redone with the frontend-design skill installed by the user: one hue per voice (saffron for Bergson, blue for the agent, green for the tools, vermilion for a term), cold ground instead of cream, no white panel, the thread of a passage as the one strong element; the whole app follows, through the tokens. Still to be judged by the user.
- Terms are clickable in the user's question and in the notes of the tree, not only in the final page.
- An analysis the agent did not ask for can be computed by a button. It is marked as not seen by the agent and never enters the trace: the inquiry is over, so it cannot bias it. Making it a question put to the agent, signed by the user, waits for the chat.
- The 43 conversations of August to October, made with the local generation since removed, are deleted from data/app.db; full copy in data/backups/app-2026-12-24.db (gitignored).

2026-12-24, the user on the new look: an excellent starting point for the frontend. The unaided reading of C09 is still to be done.

2026-12-27: the user has read C09 on screen and finds it « nickel ». The reading asked by the criterion is done. Left here: the journal of the calls (point 4 of the first plan), not built and in no other task; the map of sort_uses and the tree of the groups are in task-charts-of-the-lexical-tools.

Journal of the calls, agreed with the user on 2026-12-27: at the bottom of the page, after the tree, folded until clicked; the calls in the order they were made, each line leading to its question. Not merged with the tree, which sorts by question. On a branch of its own.

2026-12-27: journal of the calls built (frontend/src/inquiry/CallJournal.tsx) and accepted by the user on C09. Each line gives the tool, what it was asked, the works it was limited to, how many passages came back and how many the answer cites, and leads to its question in the tree. The 27 local traces show every call; without a final page, nothing is said of what is cited. A link to a question now stops on its title, not in the middle of what it unfolds. Nothing is left in this task: the passages set aside stay in the tree, under each search.
