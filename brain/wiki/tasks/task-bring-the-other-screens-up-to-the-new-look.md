---
id: task-bring-the-other-screens-up-to-the-new-look
type: task
title: Rethink or remove the other screens
summary: Only the conversations of the trials stay as they are; every other screen of the sidebar is deleted or
  rethought around the chat.
status: done
done_on: 2026-12-26
priority: p1
created: &id001 2026-12-24
updated: 2026-12-26
entities:
- brick-frontend
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

The look of the inquiry (task-display-the-inquiry) is the reference: tokens in frontend/src/index.css, one hue per voice, no white panel, no cream. The sidebar keeps its width on a narrow window, and the page of an inquiry was not seen there.

2026-12-26, the user widens the task (src-user-direction-after-trying-the-chat, 7): apart from the conversations of the trials (/c/2 to /c/6), all the rest of the application is to be deleted or rethought. Nothing deleted yet; proposal to settle with the user:

| Entry | State | Proposed |
|---|---|---|
| Présentation, Guide d'utilisation | describe the search without an agent, "not yet integrated" | one short page: what the agent does, how to read an answer, what each tool means (task-explain-the-tools-and-the-path-of-a-term) |
| Sources | list of the works | keep, rethought: the works, and what the corpus lacks |
| Enquêtes | 20 traces, most from tests of the harness | leave the sidebar: an inquiry opens from its conversation |
| Chercher des passages, Recherches | search without an agent; one test search ("Quel est l'âge du capitaine ?") | to decide: remove, or keep as a secondary tool |
| Réglages | empty | remove until there is a setting |

The traces of the harness tests are cited by experiments, and C09 still serves the unaided reading: take them out of the interface, not off the disk. Back up data/app.db before deleting a row.

2026-12-26, the user accepts the table and decides the open line: "Chercher des passages" and "Recherches" are removed.

2026-12-26, asked by the user for the same step: a short presentation, simple but rigorous, of each tool the agent has (the seven of the MCP server): what it computes, how to read it, what it does not prove. Same texts as in task-explain-the-tools-and-the-path-of-a-term, from one source.

2026-12-26, done on feat/guide-and-sources (dec-interface-around-the-chat). Checked in Chrome on a copy of the database: /c/2 to /c/6, C09 at its address, guide and sources, also in a frame of 390 px; the eight facsimile links open the right book. The test search (conversation 1) was deleted with the user's agreement, after a backup (data/backups/app-2026-12-26-before-cleanup.db); no trace touched.

Asked by the user with the approval, and done: the uses by work can be sorted by date, by number of uses or by rate per 10,000 words.
