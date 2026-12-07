---
id: lim-small-gold-set
type: limitation
title: Small, partly judged question set
summary: 40 typed questions, 3 to 9 per type; most pooled passages are unjudged and count as irrelevant.
status: open
created: &id001 2026-12-02
updated: 2026-12-07
verified: checked
verified_on: 2026-12-07
entities:
- brick-retrieval-metrics
- concept-question-set
sources:
- src-audit-04-evaluation-monitoring
- src-retrieval-replay-report-n-40
- src-user-direction-on-the-question-set-extension
- src-retrieval-replay-report-after-the-first-judged-bat
affects:
- brick-retrieval-metrics
severity: medium
origin: observed
---

12 questions until 2026-12-07. Remaining weaknesses:
- Per-type figures are only indicative; 4 unanswerable questions cannot calibrate an abstention threshold.
- 461 of the 526 pooled top 10 passages are still unjudged (5 of 36 questions done), so nDCG@10 is provisional (task-judge-the-unjudged-pooled-passages).
- Q001-Q012 have no supporting quote and every passage graded 2.
