---
id: task-open-cited-passages-without-a-trace
type: task
title: Open cited passages without a trace
summary: A passage cited in any answer opens beside the thread, even when the agent built no question
  tree.
status: done
done_on: 2026-12-26
priority: p1
created: &id001 2026-12-26
updated: *id001
entities:
- brick-frontend
- brick-http-api
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Asked in src-user-direction-after-trying-the-chat (1). Seen in the code on 2026-12-26:

- the text of a passage is served only within a trace (`/traces/{id}/passages/{pid}`), and Chat.tsx gives no `onOpen` to an answer without a finished trace: /c/2 (Berkeley's salad) and all of /c/4;
- the references themselves are already known to the thread (`passagesMet`).

Proposed: a route that gives a passage by its id alone; the side panel then shows its text, reference and the quoted words marked, without the path, which does not exist there. The searches of the reflection open their passages the same way.

Seen on the way: in /c/2 the stored answer begins with the technical line "Passages: bergson_1934_PM_s5_p9, ...", asked by section 7 of dissect. It must not reach the reader.

Built on 2026-12-26 as proposed: `GET /chat/{id}/passages/{passage_id}` finds the quotes of the thread's answers in the passage (`find_citations`). A passage also opens on its text alone when the trace is unreadable, unfinished, or does not hold it. The "Passages:" line is taken off new answers (src/api/runs.py). Seen in Chrome on copies of /c/3 and /c/4.
