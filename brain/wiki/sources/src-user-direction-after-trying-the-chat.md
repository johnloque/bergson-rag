---
id: src-user-direction-after-trying-the-chat
type: source
title: User direction after trying the chat
summary: 'Message of 2026-12-26 after several real conversations: results far above expectations, and
  seven remarks on the chat, the tools and the question tree.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-26
consulted_on: 2026-12-26
entities:
- brick-frontend
- brick-generation-harness
- ms-phase8-interface
- ms-phase7-agent-harness
---

The user tried the chat on several conversations (/c/2 to /c/6 in data/app.db) and is very satisfied: the result is far above their expectations. Remarks, as given:

1. Even when no tree is built, the cited passages should open on a click, to be read at the side.
2. When a question is off-topic (/c/4, very interesting all the same), the agent should not give too detailed an answer: no use spending tokens there.
3. Each tool around a word should show a functional description: the user constantly needs a reminder of the meaning of what they are consulting.
4. The path from tools to questions to results is not always clear (screenshot from /c/3, flow of "impulsion").
5. What the agent says before its reflection disappears; better kept in the conversation (/c/4, after "cherche la salade je te dis").
6. The sequence of questions in the tree often looks incongruous, the logical dependence is not evident, although the answers that come out are of great quality. Can the construction of these questions be optimised further?
7. Apart from the conversations made during these trials, all the remaining content of the application must be deleted or rethought (what the sidebar gives access to).
