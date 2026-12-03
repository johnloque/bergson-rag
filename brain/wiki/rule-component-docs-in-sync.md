---
id: rule-component-docs-in-sync
type: rule
title: Component docs follow their memory theme
summary: docs/components/<theme>.md is updated in the same commit as any change to the notes of brain/wiki/<theme>/.
status: active
created: &id001 2026-12-02
updated: 2026-12-03
verified: checked
verified_on: 2026-12-02
entities: []
sources:
- src-user-direction-2026-12-02
- src-user-direction-2026-12-03
severity: recommended
verification: The Claude Code Stop hook (scripts/hooks/claude_component_docs.py) raises no stale doc, and the component-docs pre-commit hook (scripts/hooks/check_component_docs.py) passes or was skipped with SKIP=component-docs because the doc is unaffected.
applies_to:
- project
derives_from:
- src-user-direction-2026-12-02
---

## Statement

Each theme folder of the wiki has a status file in docs/components/ (what is in place, what remains, open
questions), derived from its notes. When a theme's notes change, its doc is reviewed and updated in the same
commit; a new theme folder gets a new doc. The memory stays the source of truth.

## Rationale

The docs are read by people who do not browse brain/; without this they drift. A hook can detect a stale
doc but not rewrite it. In Claude Code, a Stop hook asks the agent to update the doc at the end of the turn in
which the notes changed; the pre-commit hook catches what is left (edits made outside Claude Code).
