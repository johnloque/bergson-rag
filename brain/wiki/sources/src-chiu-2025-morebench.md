---
id: src-chiu-2025-morebench
type: source
title: 'Chiu et al. 2025: MoReBench'
summary: 1,000 moral scenarios with 23,018 rubric criteria written by 53 moral philosophers; grades reasoning
  procedure.
origin: external
kind: article
access: https://arxiv.org/abs/2510.16380 (ICLR 2026)
consulted_on: 2026-12-04
entities:
- brick-judge-calibration
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). 23,018 weighted criteria (-3 to +3) by 53 philosophers, expert kappa 0.75; per-criterion yes/no judge chosen by F1 and cost (GPT-oss-120b 76.3 macro-F1); length-corrected score; private test split. Template for our per-question rubrics.
