---
id: dec-one-thread-where-the-agent-sorts-each-message
type: decision
title: One thread where the agent sorts each message
summary: 'No mode to choose: the agent sorts each message and does the least work that answers it; an inquiry
  that changes gets a complete new version, the old one stays.'
status: active
created: &id001 2026-12-24
updated: 2026-12-25
decided_on: *id001
verified: unchecked
entities:
- brick-frontend
- brick-generation-harness
- brick-mcp-server
sources: []
rejected_options:
- a switch between exchange and inquiry
- reopening the closed trace
- recording objections in the conversation alone
- follow-ups shown in the tree of the first trace, a correction under the first answer
- guessing the meaning of an ambiguous message
---

## Context

A first mock-up let the user choose between a short exchange and an inquiry. The user refused the switch on 2026-12-24 (the agent is there to sort the question). On 2026-12-25 the user asked that sending messages be the only action needed, and that a trace once shown never change; the cases and the versions below were then agreed.

## Choice: sorting

- One thread, one composer, no mode, no action needed but sending messages. The agent shows in one line how it understood the message; the user corrects it by another message.
- **New question**: sorted by dec-query-typology-graph. Type 1 gets a direct answer, without a tree. Any other type starts an inquiry, sized to the question, without asking; it can be stopped.
- **Message on an inquiry already made**:

| Case | Response | New version |
|---|---|---|
| Explanation ("what do you mean?") | message, from the trace | no |
| Justification ("what does it rest on?") | message: passages and steps of the trace | no |
| Rewording (shorter, for another reader) | message | no |
| A tool asked for by name | its result in the thread, with a short comment | no |
| Objection | the agent reads again the passages at stake, then holds its position with a quote or corrects itself | only if it corrects itself |
| Omission pointed out (a work, a passage) | targeted search | if the tree, a verdict or the answer changes |
| Going deeper into a point | inquiry taken up on that point, without asking for agreement: the message is the agreement | yes |
| Reframing of the question | inquiry taken up from q0 reworded | yes |
| "Do it all again" | inquiry from scratch | yes |
| Another subject | treated as a new question | no, a new inquiry |

- **Obscure or ambiguous message: the agent asks for clarification** and starts nothing before the reply.
- Mixed message (an objection and a new question): both are treated, in order.
- Question on the tool or the corpus, greeting, off-topic: a plain message.
- Remark or stop during an inquiry: taken into account on the way, if the streaming trial shows it can be.
- When going deeper is the agent's idea, it proposes it in one sentence and the user replies in the chat.
- "Discuter ce passage" is at most an optional shortcut.

## Choice: versions

- A trace once shown is never changed. A new version is made when the tree, a verdict or the answer changes; otherwise the exchange stays a message.
- The old version stays open to reading as it was, with a link to the one that revises it.
- The new version is complete: whole tree, whole answer. It names the message that caused it and says what changes.
- Each element is marked taken over, revised or new, so that nothing taken over looks read again.
- The hypotheses of a new version are written after the earlier one was read; the trace says so.
- The server copies what is taken over; the agent redoes only what is needed, except when all is done again.
- An objection where the agent holds its position, and a tool asked for by name, leave a discussion note linked to the version, which itself does not change.

## Alternatives

- A switch between exchange and inquiry: gives the user the agent's work.
- Reopening the closed trace: the record of the first inquiry would no longer be what was done.
- Follow-ups in a small trace shown in the first tree (chosen on 2026-12-24, dropped on 2026-12-25): what is shown would change, and the versions could not be told apart.
- The conversation alone: the objection and its passages would leave no trace.
- Taking the least costly reading of an ambiguous message: refused by the user.

## Consequences

- The dissect skill lacks the sorting of follow-ups; the trace format lacks the version, its cause, the origin of each element and the discussion note. Both changes are shown to the user before they are made.
- The mock-up (data/harness/chat-mockup, untracked: it holds a real trace; its exchanges are invented) predates the versions: it shows the correction under the first answer.
- Not established: that a remark can reach the agent during an inquiry, and that an inquiry goes on once the page is closed. To try with streaming; dropped from the first version if fragile.
- Extends dec-assistant-ui-chat-shell, still proposed.
