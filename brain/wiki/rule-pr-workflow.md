---
id: rule-pr-workflow
type: rule
title: Every change goes through a typed branch and a PR
summary: 'Solo PR workflow: feat/fix/exp/docs/chore/refactor branches, conventional commits, merged with their commits.'
status: active
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities: []
sources: &id002
- src-contributing
severity: recommended
verification: git log of main shows only merges of PRs; branch names follow <type>/<kebab-case>.
applies_to:
- project
derives_from: *id002
---

Branches are named after the feature, not the sprint.

Until 2026-12-29 the rule said squash merge; the PRs were in fact merged with their commits, and CONTRIBUTING.md now says so.
