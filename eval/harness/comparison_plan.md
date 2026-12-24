# Harness (dissect v4) against dissect v3: rule written before any session (2026-12-21)

Agreed with the user before the first session. Script: `eval/scripts/run_harness.py`; runs in `data/harness/`, outside git.

## Questions (eval/s9/questions.yaml)

C04, C03, C08. C07 replaces a question if the v4 skill has to change after a session. Left out: C01 (used to tune the
harness), C02 and C10 (the user has read pages on them in S9). C03 and C04 call for `lexical_field` and `sort_uses`; C08
gives the lexical tools little to do. No tool is forced: one that is not called is reported so.

## Conditions

- Both: `claude -p "/dissect <question>"`, claude-opus-5-5, effort medium, empty folder, no built-in tool, one session per
  question, one at a time, at most 5 $ and 20 minutes. Same added instruction: the answer is at most 500 words.
- v4: `.claude/skills/dissect/SKILL.md`, the seven bergson tools.
- v3: `eval/harness/dissect_v3.md`, `search` and `read_span` only (at most 5 searches, says the skill).
- Two whole sets are compared: a difference will not say whether it comes from the tools or from the loop.

## Reading by the user, about 7 pages

1. Three pairs of answers A/B, order drawn for each question. The script removes the passage list, its queries and the
   trace id; any other edit is listed in `data/harness/edits.yaml`. Per pair: A, B or tie; slight or clear; one sentence.
2. Then, preferences recorded, one trace drawn among the three, on one page, judged alone: is it the way of a
   doctoral student, and which step sounds wrong?
3. Then the key is opened. Works and citations per version are shown only then: they would give the versions away.

## Rule

- Failed v4 session (trace not closed, budget or time exceeded): counts as a clear preference for v3, not run again.
- Technical incident, either side (API cut, tool answer truncated): session void, cause fixed, run again.
- Success: v4 preferred on at least 2 questions of 3, one of them clearly; no clear preference for v3; three traces
  closed; every v4 citation exact; no serious fault in the trace read. Then v4 is adopted.
- Failure: v3 preferred on at least 2 of 3. Then v3 stays the skill.
- Anything else: undecided; the user says whether the trace alone is worth the extra cost.

Three questions without repeats orient a choice; they prove no difference.

## Without a judge

Works opened (text returned, not a lead) and cited; quotes found word for word in a passage read in the session (only
typography and the case of the first letter are forgiven); calls per tool, time, cost; tool answers all whole; for v4, trace closed, writes refused, questions, passages set aside.
