---
id: task-keep-off-topic-answers-short
type: task
title: Keep off-topic answers short
summary: Off the corpus, the agent answers in a sentence or two and spends little; a link to Bergson that
  the user insists on is searched.
status: todo
priority: p1
created: &id001 2026-12-26
updated: *id001
entities:
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

Asked in src-user-direction-after-trying-the-chat (2). dec-one-thread-where-the-agent-sorts-each-message only says "a plain message" for the off-topic case, and the dissect skill does not speak of it.

/c/4 is the test case: a full recipe for fried chicken, then a second one for a salad, before any search for the word; about 0.67 $ for six answers. But the user's insistence led to a real find, Berkeley's salad (bergson_1934_PM_s5_p9).

Proposed rule, its text to be shown to the user before it is written:
- off the corpus: one or two sentences, no content from outside (no recipe), and a lead towards Bergson if there is a real one;
- as soon as the user asserts a link with the texts, search the corpus before denying it, with their own words first.

Check: replay the messages of /c/4, compare length and cost (paid sessions: ask first).
