---
id: dec-v1-calls-each-reader-s-own-claude-code
type: decision
title: V1 calls each reader's own Claude Code
summary: 'V1 ships with the current setup: the tool calls the Claude Code each reader installed and signed
  in to; no written approval awaited.'
status: active
created: &id001 2026-12-27
updated: *id001
verified: checked
verified_on: 2026-12-27
entities:
- stack-claude-code
- brick-generation-harness
sources:
- src-user-direction-on-the-terms-for-v1
- src-anthropic-terms-for-code-each-person-installs
decided_on: 2026-12-27
rejected_options:
- wait for Anthropic's written approval before publishing
- ask each reader for an API key
justified_by:
- src-anthropic-terms-for-code-each-person-installs
---

Decided by the user on 2026-12-27, for v1 at least. Replaces the condition of written approval in
dec-two-generation-backends; the rest of that decision holds. The texts neither name nor bar this form.

Kept: Claude Code unmodified and installed by the reader, no sign-in or credential handled, no usage paid for
others, no Anthropic name or logo in the tool's name.

To tell the readers: an inquiry draws on their plan; their questions go to Anthropic and may train its models
unless they opt out; they must be 18 or older.

Read again if the terms change, or when `--bare` becomes the default of `claude -p` (announced, no date): that
mode ignores the subscription login and does not load the dissect skill.
