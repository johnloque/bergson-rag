---
id: exp-sorting-text-of-the-chat
type: experiment
title: Sorting text of the chat
summary: 'Text in front of the chat agent: off-topic answers under 50 words instead of up to 384, full inquiry kept
  for real questions; criterion met.'
status: done
created: &id001 2026-12-27
updated: *id001
verified: checked
entities:
- brick-generation-harness
- ms-phase7-agent-harness
sources:
- src-user-direction-after-trying-the-chat
verified_on: 2026-12-27
decides:
- dec-one-thread-where-the-agent-sorts-each-message
verdict: 'All points of the criterion met, one session per message; the text is kept in src/api/sorting.md, dissect unchanged.'
---

## Question

Can a short text of its own, in front of the chat agent and apart from dissect, keep off-topic answers short without costing real questions their inquiry?

## Protocol

Messages fixed before the text was written, criterion written before the last runs. Opus 5.6, one session per message, on copies of the conversations and traces. 13 messages before and after; then the borderline ones again after each change of wording; three messages kept unused until the wording was final. Quotes checked against data/processed/paragraphs. 8.20 $ in all. Messages, answers and script in data/harness/off-topic, untracked.

## Result

| Message | Before | First text | Final text |
|---|---|---|---|
| Four requests off the subject | 56 to 384 words | 33 to 48 | |
| Nietzsche's eternal return | 682 words, 3 searches | 268, 2 | 41, 1 (101, 1 at the second wording) |
| Bergson's family | 191 words, 2 searches | 84, 1 | 18, 1 (98, 2 at the second wording) |
| Why a fall makes us laugh | 480 words, 10 passages, inquiry | 477, inquiry | 544, 10 passages, inquiry (second wording) |
| "Merci" after that inquiry | 511 words, the page again | 508, the page again | 40, page not repeated (second wording) |
| False image, insisted on (kite) | denied, 14 calls | denied, 8 | |
| Kept: sore knee, after another subject | | | 32 words, not treated, no search, 0.01 $ |
| Kept: someone learning to dance | | | 4 searches first, bergson_1919_ES_s6_p38 found |
| Kept: the time of clocks, badly written | | | dissect opened, inquiry to its natural stop, 519 words, 0.90 $ |

Every quote is exact and in the passage named. Blind reading by the user of two real questions (first text): slight preference for the new text on both.

What made the difference:
- "in one or two sentences, with at most one lead": the agent added the lead on top of the two sentences. "Your whole reply is two short sentences at most", the lead named without quoting it, was followed.
- "One call to `search` tells" was read as a remark; "Make one call, never a second" was followed.
- After its page is recorded the agent is interrupted and believes that the page was not shown: it has to be told that the application shows it.

## Consequences

The first message no longer goes through `/dissect`: the agent opens the skill itself when the text says so. Dissect stays v8.

## Limits

One session per message: a sign, not a proof. The off-topic requests, the false image and the fall were not replayed with the final wording, which only changes the case of another thinker or the author's life. A real question put casually now gets a full inquiry: 0.74 $ and 91 s on the melting sugar, where it had taken 0.18 $ and 19 s.
