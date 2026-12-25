---
id: task-replace-the-chat-shell-with-assistant-ui
type: task
title: Replace the chat shell with assistant-ui
summary: Threads, composer and streaming on assistant-ui, fed by FastAPI over Assistant Transport; one component
  per retrieval tool.
status: doing
priority: p2
created: &id001 2026-12-08
updated: 2026-12-25
entities:
- brick-frontend
- brick-http-api
- stack-assistant-ui
- stack-assistant-stream
- ms-phase8-interface
milestone:
- ms-phase8-interface
depends_on:
- task-check-assistant-ui-with-the-current-frontend-stack
---

See dec-assistant-ui-chat-shell; FastAPI drives the harness and translates its events (q-agent-loop-location).

Behaviour of the thread: dec-one-thread-where-the-agent-sorts-each-message. The present search screen without an agent stays, as "Chercher des passages".

## Plan of the branch feat/assistant-ui-chat (step 1 done on 2026-12-25)

1. Streaming trial without a paid session: FastAPI replays a recorded or fictitious run with assistant-stream, and assistant-ui shows it. The calls of C09 (t-20261224-e67b047b) came in bursts at about 2, 4, 21, 36 to 41 and 100 s, the whole session at 184 s: a base for a replay. Try here too: stopping, leaving the page and coming back, a remark sent during the inquiry.
2. Pin the versions, show the result to the user, then make dec-assistant-ui-chat-shell active or drop it.
3. The thread: first message, inquiry in progress, finished inquiry with the components of frontend/src/inquiry/ (tree and passage in the side panel; the flow of a term is about 1,190 px wide and opens over the page, not in the thread).
4. The harness behind it (dec-two-generation-backends). A real session costs (1.36 $ for C09): only with the user's agreement.
5. Follow-ups on an inquiry (task-discuss-an-answer-with-the-agent): show the text of the skill and the field of the trace to the user before changing them.

## Result of the streaming trial (2026-12-25, no paid session)

`src/api/chat_trial.py` replays a recorded trace (`BERGSON_REPLAY_TRACE`), `frontend/src/routes/ChatTrial.tsx` shows it at `/essai-chat`. No text of the corpus in the repo: the trace is read from data/traces.

Protocol: Assistant Transport (the server owns the thread and streams its state), not Data Stream, which has no resume (documentation of 0.16). Seen in Chrome, trace t-20261224-e67b047b at its own pace:
- steps shown as they come, bursts at 2, 4, 21, 36 to 41 and 99 to 102 s; the pace of the answer is made up;
- stopping ends the run on the server and keeps what was done;
- leaving the page (inside the app, or reload) and coming back: the run went on, the page catches up and follows;
- a remark enters the thread at once, the run goes on under it;
- connection cut: message and a button that takes the run up again (not in the plan, added).

What the library does not do, written by hand:
- a message sent during a run waits for its end, and Enter does nothing: remarks have a route of their own;
- its stop only closes the stream: `onCancel` calls a stop route;
- nothing resumes by itself: the page asks the server, then calls `resumeRun`.

Fragile or not shown:
- that a real agent reads a remark on the way, or stops at once: the replay only proves the transport. To try with the harness (step 4);
- threads and streams are in memory, one process: a restart of the API loses them. To store in the database at step 3;
- `useAssistantTransportRuntime` is marked alpha, and the message converter `unstable_`; both sit in one file;
- the documentation announces a change of the default wire format: the protocol is named explicitly;
- 58 s without an event in C09: a keepalive goes out every 15 s, not tried behind a proxy;
- the page of the chat weighs 176 kB compressed, loaded apart (the rest of the app: 154 kB);
- narrow screens not checked.

## The user on the trial (2026-12-25)

- Accepted: the wait and its silences, a remark on the way, the stop, the run that goes on during navigation.
- Asked: the detail of the searches is very useful, but must sit inside the flow of the agent's reflection, not in a list apart.

What the recorded C09 session holds for it: its thinking blocks are empty (their text was not kept), and it says one sentence before the answer. The reflection is in the `write_trace` calls: hypotheses and questions (1, 22, 35 s), then astonishments, verdicts and answers (22, 99, 143, 148 s), in batches after the readings. `looking_for` was filled in one call. The stored trace does not time questions nor moves; the session does.

Form agreed on 2026-12-25, to build on the replay of C09 and judge before the rest of step 3: one narrative. First the type of question identified, as a step, like a tool call, not in the body of the answer. Then, for each question: the question, the hypothesis, its searches on one line each (detail on click), what is found, the verdict. In time the dissect skill is to be adjusted (a reason for each search, at least): its text is shown to the user first.

Material, untracked, never to be committed (real passages): data/harness/chat-mockup (`python3 -m http.server 8766 --bind 127.0.0.1` in its dist folder, screens ?ecran=1 to 4; main.tsx and mock.css are its source) and data/harness/assistant-ui-trial (static thread, assistant-ui 0.16.0, useExternalStoreRuntime).

Seen on the mock-up:
- it predates the versions of a trace (decided on 2026-12-25): it shows a correction under the first answer, no longer wanted;
- the question tree is crushed in the narrow side panel: let the status go under the title (rules `.panel.is-beside .inq-*` in mock.css); not in the app yet;
- an inquiry in progress must list each child under its parent, not in the order of ids;
- narrow screens were never checked, neither here nor on /enquetes.

The assistant-ui and frontend-design skills installed by the user in .claude/skills, with .agents/ and skills-lock.json, are left untracked on purpose.
