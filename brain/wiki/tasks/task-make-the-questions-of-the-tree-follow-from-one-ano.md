---
id: task-make-the-questions-of-the-tree-follow-from-one-ano
type: task
title: Make the questions of the tree follow from one another
summary: 'Sub-questions often look incongruous: say what each one brings to its parent, and test whether
  the tree reads better.'
status: done
done_on: 2026-12-27
priority: p1
created: &id001 2026-12-26
updated: 2026-12-27
entities:
- brick-generation-harness
- brick-mcp-server
- brick-frontend
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

Asked in src-user-direction-after-trying-the-chat (6). The answers are of great quality: whatever changes must not cost them that.

Read on the three trees of the trials (t-20261225-4b8577b5, t-20261226-c4b83bbd, t-20261226-6ec9bf71), 22 sub-questions:
- 16 were written as the first plan (`skeleton`) and say nowhere why they serve the question above them; only the 6 born of a reading have a `raises` note. The missing link is not recorded, so the interface cannot show it;
- the skill asks for general questions, understandable without the author (dec-more-philosophical-dissect). That detaches them from their parent: "Que montre l'amour d'une mère sur ce qu'est un vivant ?" under a question on women;
- the `work` of a question is not shown, neither in the thread nor in the tree: three questions on motherhood look unrelated when they follow it through 1907, 1919 and 1932;
- the questions of a level are written and searched together, so their order means nothing;
- some are digressions: in /c/3, whether life can prevail over death.

These causes are read from the traces and the skill, not tested.

Proposed, in this order:
1. Display only, no change of the skill: show the work and, for a question born of a reading, its reason beside it.
2. A field on each sub-question, written before its searches: what its answer decides for the question above ("if yes, ...; if no, ..."). No question without it. This also discards digressions.
3. Order the questions of a level: the one whose answer the others need comes first.
4. Keep the general wording, but let it name the notion that ties it to its parent.

Points 2 to 4 change the skill and the trace format: text shown to the user first; no wording that asks the model for its own thinking (dec-reports-on-the-texts-not-on-the-agent). Test: run again two of the three questions (about 0.8 to 1.5 $ each, ask first), the user compares the trees, then the answers, under a criterion written before.

2026-12-26, decided by the user (dec-every-sub-question-says-what-it-starts-from, which holds the measures): each sub-question clearly shows what it starts from, a passage, a tool result without passage, or a partial conclusion. This comes first and changes the skill, the trace format and the display together; it replaces point 1 for the reason of a question.

Existing pieces: `from_leads` on a question, `raises` (`creates`, `rests_on`), `from_words` on calls only (src/trace/model.py, checks in src/trace/service.py), "Ce qui l'a fait naître" in frontend/src/inquiry/QuestionTree.tsx. Old traces must stay readable, and show that no source was recorded.

Settled by the user on 2026-12-26:
- a search for the parent question before its one-question-per-work children: yes, after the trial, to know what caused what;
- hypotheses that set two defensible answers against each other: tried alone, later;
- a mark on a query that nearly repeats a passage not yet returned: built.

Built on 2026-12-26: skill v8, trace format 3, display in the tree, the thread and the guide. The paid trial (C09 and "la grande chevauchée") fails if three or four of the usual first questions of C09 come back with a starting point merely added; the three full C09 runs with v7 ask the same four.

Criterion, written before the trial. The questions change if at least two of those four disappear or bear on something else, and at most one question in four could be asked as it stands without its starting point. The answers stay as good if the user, reading blind, judges neither new answer worse than the old one; exactness of the quotes and number of works cited are checked too. Two inquiries give a sign, not a proof.

Done on 2026-12-27 (exp-dissect-v8-against-v7): the answers pass, the questions fail. Left: change the questions themselves, starting with the two proposals above, one at a time.

2026-12-27, dissect v9, agreed with the user before coding: when the starting point of a question allows two readings, the question asks what separates them and its hypothesis sets them against each other, each with its words or result, then says what would decide; otherwise it stays a single claim. The hypothesis stays a text (format 3 unchanged): `confirmed` means that the first reading holds, `refuted` that it is excluded. v8 frozen in eval/harness/dissect_v8.md.

Criterion, written before the runs. C06 with v8 and v9 (no answer to it found in the project, hence a truly blind reading), C09 with v9 against the v8 session already there; about 4 to 6 $. The trial fails if one of the three fails:
1. The questions change: on C09, at least two of the three usual questions still in v8 (real or fictitious, measured time, fiction from space) disappear or bear on something else, a rewording being the same question; and on both, at least half of the sub-questions have no equivalent in the v8 tree.
2. The alternatives are true: at least two good ones in all, at most one false in four. False if one of these holds: a reading has no support, or an inexact quote or one not yet read (checked by run_harness.py); the two can be true together, or say the same; one is already excluded by the starting point, or is a view reported to be rejected; the passage named would not decide. The agent sorts and gives the whole list with a reason; the user checks two drawn by lot. Also counted: starting points that allowed two readings and got a single claim. Warning sign: the first reading always wins.
3. The answers stay as good: on C06 the user does not judge v9 worse, blind; on C09 not clearly worse (the v8 answer is already known); every quote exact; at most one work cited less than v8. Answers are read before the trees.
Three sessions give a sign, not a proof: on C06 a part of the difference may be chance from one session to the next.

Done on 2026-12-27 (exp-dissect-v9-against-v8): the three points fail, v8 is back. Left: what each question decides for the one above it (point 2, chosen: v10 below), or replaying an inquiry without the passage a question names.

2026-12-27, dissect v10, worded by the user: v8 plus two additions, nothing else. Part 3: the `note` of each `raises` move ends with what the answer decides for the question above, in two outcomes still possible. Part 4, point 7: the parent's answer says which outcome the texts bear out, or that they are silent or say something else. Frozen in eval/harness/dissect_v10.md; put in use only if the trial succeeds and the user agrees.

Criterion, written before the runs. C09 and C06 with v10, one session each, against the v8 sessions already there; 3.50 $ at most in all, any more needs the user's agreement. The trial fails if one of the four fails:
1. True stakes for at least 3 sub-questions in 4. False if the answer above would be the same in both cases, if the passages already read exclude an outcome, or if the stake says the question again. The agent sorts them all with its reasons; the user checks two per inquiry, drawn by lot.
2. Stakes that serve: for at least 3 settled sub-questions in 4, the answer above says which outcome was borne out, or that the texts are silent.
3. Questions that follow better: the user compares, blind, the v8 tree and the v10 tree of each inquiry, questions alone, without notes or stakes. v10 must be preferred at least once and v8 never. The trees are shown before the answers and before the agent's sorting of the stakes.
4. Answers as good: none clearly worse in the user's eyes, every quote exact, at most one work cited less than v8.
Warning sign, not a failure: the expected outcome is always the one borne out.
Limits: two inquiries are a sign, not a proof; the user has already read the v8 answers.

Done on 2026-12-27 (exp-dissect-v10-against-v8): two points of four fail, v10 is not kept. Closed with the user's agreement, without the questions having clearly improved: what remains is lim-some-questions-of-the-tree-follow-loosely.

Test: besides the answers, see whether the questions themselves change, since a source may be found afterwards.
