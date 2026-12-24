# Dissect v5 against v4: rule written before any session (2026-12-21)

Agreed with the user before the first session. v5 is the skill changed under dec-more-philosophical-dissect. Script:
`eval/scripts/run_harness.py`; runs in `data/harness/`, outside git.

## Questions (eval/s9/questions.yaml)

C07 and C05; C09 is kept in reserve, for an undecided result. None was used to tune the skill, whose text takes
nothing from them. While checking the tool before writing, the assistant looked at `lexical_field` on *intuition* (C05).

## Conditions

- Both: as in comparison_plan.md (`claude -p`, claude-opus-5-5, effort medium, empty folder, no built-in tool, 5 $ and
  20 minutes at most, answer of 500 words at most), with the seven bergson tools.
- v4: `eval/harness/dissect_v4.md`, on the server of commit 2ebe653. v5: `.claude/skills/dissect/SKILL.md`, on the server
  that knows `expects` and `astonishment`. The script checks which server answers before each session. The two v4
  sessions run first, then the server is restarted.
- Expected: v4 1.1 to 1.5 $ and 2 to 4 minutes a session (measured on C03, C04, C08); v5 1.5 to 2.5 $ and 3 to 6 minutes
  (a guess). About 5 to 8 $ in all, 20 $ at the very most.

## Reading by the user, about 6 pages

1. Two pairs A/B, order drawn for each question, edits as in the first plan. Per pair: which page makes the problem
   and the author's answer better understood: A, B or tie; slight or clear; one sentence.
2. Then, preferences recorded, the tree and the reports of astonishment of one v5 trace, drawn by lot: do the reports
   steer the inquiry, or are they written for form's sake?
3. Then the key.

## Rule

- Failed session (trace not closed, budget or time exceeded): a clear preference for the other version, not run again.
  Technical incident: void, run again.
- v5 adopted: preferred on at least one question, v4 preferred on none; both v5 traces closed by a natural stop; every v5
  quote exact; reports not judged written for form's sake.
- v5 rejected: v4 preferred on both, or clearly on one while v5 is preferred on none. Then v4 comes back.
- Anything else: undecided; C09 is run, with the user's agreement.

Two questions without repeats orient a choice; they prove no difference.

## Measured, without a judge

These say what to correct next; they do not decide. For v5 we hope for the value in brackets.

- `lexical_field`: calls per mode [both modes in each session]; cited passages they may have brought [at least one over
  the two sessions]: a word the tool gave, absent until then from the question and from what the agent wrote, then asked
  for, and the passages first met in that answer. Checked by hand.
- Questions opened by a reading and questions reshaped [at least one per session].
- Sub-questions that copy the texts: four words in a row found in the corpus, titles, grammar and the user's own words
  left out [none]. A paraphrase escapes this count. Same count on the queries, for information: 8 of 13, 12 of 15 and
  3 of 7 in the v4 sessions already run.
- Expectations noted [every question]; reports [one per level]; first-level questions about one work [none].
- As before: works and passages read and cited, exact quotes, time, cost.

## Check of the corrected reports on C09 (agreed 2026-12-22, before the session)

After the test, the skill asks for a report once the passages found for a question, or a group of sibling questions, are
read, before the next level; the report starts from the expectations as written; a surprise left unsettled becomes a
question. One v5 session on C09, no comparison, about 1 to 1.50 $. The corrections stay if: every question or group read
has its report before the next searches; each report recalls the written expectations faithfully; at least one question
is opened or reworded, or each "nothing changes" rests on a reading; the difficulty left in the answer is in the tree. The
user reads the tree and the reports (about one page): are the questions opened real ones?

2026-12-24, before the session: it will run v6 (v5 reworded, `hypothesis` for `expects`) on claude-opus-5-6, since the API
refuses v5 on claude-opus-5-5. The rule is unchanged; cost and answer are not comparable with the v4 and v5 sessions.
