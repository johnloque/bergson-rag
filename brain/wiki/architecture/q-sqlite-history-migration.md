---
id: q-sqlite-history-migration
type: question
title: Conversation history migration
summary: Migrate the SQLite history (47 turns, 53 generations) to new ids, or reset it?
status: open
created: &id001 2026-12-02
updated: *id001
verified: partial
verified_on: *id001
entities:
- brick-conversation-persistence
sources:
- src-audit-05-open-questions
about:
- brick-conversation-persistence
default_hypothesis: Simple migration through legacy_ids; loss acceptable if it fails.
decider: user
---

Decider: the user. Default hypothesis: Simple migration through legacy_ids; loss acceptable if it fails.
