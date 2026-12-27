---
id: task-keep-off-topic-answers-short
type: task
title: Keep off-topic answers short
summary: Off the corpus, the agent answers in a sentence or two and spends little; a link to Bergson that
  the user insists on is searched.
status: done
done_on: 2026-12-27
priority: p1
created: &id001 2026-12-26
updated: 2026-12-27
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

2026-12-27, agreed with the user: the rule is not in dissect but in a short text of its own, `src/api/sorting.md`, in front of the chat agent for the whole thread; the agent opens dissect itself for a real question. Dissect stays v8.

First trial (13 messages before and after, one session each, 5.49 $, on copies; messages, answers and script in data/harness/off-topic, untracked; three messages kept unused for the end):
- off-topic: 33 to 48 words instead of 56 to 384, nothing carried out, 0.036 $ instead of about 0.095 $ once the cache is warm;
- real link found, false one denied only after 8 queries, both with exact quotes; a real question opens dissect and completes its inquiry;
- not met: length on the two borderline messages (268 and 84 words for 60), because the rule lets the agent answer from the texts when they do speak;
- not met: after an inquiry, "merci" brings the whole page again, before as after. The application interrupts the agent once its page is recorded, and the agent believes that the page was not shown.

The user's blind reading, 2026-12-27: the new text slightly preferred on the melting sugar (more to think about, better structured), very slightly on the fall (wording; same philosophical content). On the sugar the agent now opens a full inquiry, where it had answered after one call: 0.74 $ and 91 s instead of 0.18 $ and 19 s.

2026-12-27, closed: two corrections agreed, then a third wording of the borderline case, also agreed. All points of the criterion met, the three kept messages included (exp-sorting-text-of-the-chat). 8.20 $ in all.
