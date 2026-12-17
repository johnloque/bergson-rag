# Rating task (spike S9, rerun)

Nine pages answer the same question on Bergson: `eval/s9/rerun_blind/<QUESTION>_1.md` to `<QUESTION>_9.md`. For each page,
say whether it shows the features below. Read only this file and the nine pages: no brain/ (whatever CLAUDE.md says), no
plan, key, answers or other ratings. Judge what the page says, not whether it is right or well written. Do not rank the
pages, and expect any number of `yes`, from none to all.

Verdicts: `yes` (stated clearly), `partly` (suggested, or said in passing without being used), `no`.

C02 (do the false problems of freedom, nothingness, disorder and the possible come from one confusion?):

- `C02-a`: the page says that freedom differs from the other three in kind or direction: freedom is a real fact and only
  its problem is false, whereas the others are empty or false ideas (or any equivalent asymmetry). Saying only that its
  confusion is another one (duration and space) is `no`.
- `C02-b`: the page explains the retrospective illusion: what is done, or real, is projected back as if it existed
  beforehand.

C10 (do comic rigidity, motor habit and moral obligation belong to one automatism?):

- `C10-a`: the sub-questions of the section « Découpage » cross the three notions (a common trait, a function, a limit)
  instead of taking them one by one. Mixed: `partly`.
- `C10-b`: the page separates what the three automatisms share in form from what differs in their function.

Write `eval/s9/rerun_ratings_<QUESTION>_<RATER>.jsonl`, one object per page and feature:
{"page": "C02_1", "feature": "C02-a", "verdict": "yes", "evidence": "<short quote of the page>", "why": "..."}

Write no other file, delete nothing, do not commit. Report in three lines at most, with the hardest cases.
