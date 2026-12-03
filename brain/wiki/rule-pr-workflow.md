---
id: rule-pr-workflow
type: rule
title: Every change goes through a typed branch and a PR
summary: 'Solo PR workflow: feat/fix/exp/docs/chore/refactor branches, conventional commits, squash merge into main.'
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities: []
sources: &id002
- src-contributing
severity: recommended
verification: git log of main shows only squash-merged PRs; branch names follow <type>/<kebab-case>.
applies_to:
- project
derives_from: *id002
---

Branches are named after the feature, not the sprint.
