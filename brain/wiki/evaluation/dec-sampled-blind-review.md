---
id: dec-sampled-blind-review
type: decision
title: Sampled blind review of pooled judgments
summary: The agent grades the pooled passages; the user grades about 40 random ones blind; the measured
  error rate is simulated to test each conclusion.
status: active
decided_on: 2026-12-07
created: 2026-12-07
updated: 2026-12-13
verified: unchecked
entities:
- brick-retrieval-metrics
- concept-question-set
sources:
- src-user-direction-on-the-question-set-extension
rejected_options:
- the user reviews every pooled passage (461 left, no time)
- agent grades used without a human check
---

Steps, fixed before grading the last 23 questions:
1. The agent grades every pooled passage without seeing configuration or rank, marks its doubts, and the origin of each grade (user or agent) is recorded.
2. The user grades about 40 passages drawn at random among the agent's 0, 1 and 2, without seeing its grade.
3. Acceptance: at most 1 of the 40 differs by two steps (0 against 2). Otherwise revise the guideline, regrade, draw a new sample.
4. Unreviewed grades are redrawn about 1,000 times from the measured errors. A conclusion is robust if it holds in at least 95% of the draws.
5. The user reviews more only where an important conclusion is fragile, starting with the passages that weigh most on it.

How steps 4 and 5 compute (set on 2026-12-13, explained to the user on 2026-12-14):
- Redraw: for each unreviewed agent grade g, the true grade is drawn from P(user grade | agent grade g), estimated from the random blind sample only.
- Prior: Bayes with hypothesis "the error rates are θ" and data "the blind comparisons"; a Dirichlet prior adds 0.5 per cell (Jeffreys), so each draw first takes rates from the posterior Dirichlet(counts + 0.5), then grades. Unseen errors keep a small chance and the uncertainty of the rates is carried. Prior 0 takes raw frequencies as exact (optimistic bound). Both are run; prior 0.5 is the one to quote.
- Holds: a significant conclusion holds in a draw if the difference stays significant (p < 0.05) in the same direction; a non-significant one if it stays non-significant. Percentage = share of 1,000 draws; robust = at least 95%. It measures sensitivity to grading errors, not to the choice of questions (that is the p-value).
- Weight of a passage: the change of the per-question difference between the two configurations (nDCG@10 plus MRR@10) if the grade were another, summed over the other grades weighted by P(user grade | agent grade). Only passages in the top 10 of either configuration can weigh.
- Targeted grades (step 5) are fixed in the simulation and never feed the error rates, since the pick is not random.

Sample cut to 20 by the user (2026-12-13), acceptance kept at the same rate: no two-step difference in 20.
Result on B1-B20: accepted, 0 two-step differences; exact agreement 10 of 20, 6 user grades higher, 4 lower;
weighted kappa 0.62. Grade spread close (user 5/8/7 for 0/1/2, mean 1.10, sd 0.79; agent 7/6/7, mean 1.00,
sd 0.86). The agent's doubt flag did not predict disagreement (2 of 4 doubtful, 8 of 16 sure).

Guideline, from the user's corrections of batch 1:
- 2: answers the question, even in one sentence of a passage about something else, or clearly gives the role of the notion to define.
- 1: another true answer than the expected one, the notion used or approached, the thesis without the image asked for.
- 0: shares only the theme or the vocabulary.

Evidence (batch 1, 36 grades seen by the user, a good part graded without looking at the agent's): 21 of 23 sure grades kept, 6 of 13 doubtful ones; every correction was upward.

Limits: 40 passages give the error rate within about 10 points. The pool holds only what a configuration found, so it compares configurations and does not measure what all of them miss. A new configuration brings new passages to grade.

Step 5 result (2026-12-14): the user graded the 20 targeted passages (C1-C20, eval/judgments_blind2.md). Agreement
with the agent: 16 of 20 exact, one two-step difference (agent 2, user 0), user higher 1, lower 3, weighted kappa
0.73. Not an error rate (the pick is not random): these grades are fixed in the simulation, not counted. With them,
the reranker's gain over hybrid is robust on nDCG@10 (97-100% of draws) and MRR@10 (100%).
