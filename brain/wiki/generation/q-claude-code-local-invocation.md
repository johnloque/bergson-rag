---
id: q-claude-code-local-invocation
type: question
title: May a distributed app invoke each user's own Claude Code?
summary: Can the app run the user's installed, self-logged-in Claude Code (claude -p) so Pro/Max plans generate, without offering claude.ai login?
status: resolved
resolved_by:
- dec-v1-calls-each-reader-s-own-claude-code
created: &id001 2026-12-03
updated: 2026-12-27
verified: unchecked
entities:
- stack-claude-code
- brick-generation-harness
sources:
- src-anthropic-agent-sdk-plan
- src-user-direction-2026-12-03
- src-anthropic-terms-for-code-each-person-installs
- src-user-direction-on-the-terms-for-v1
about:
- stack-claude-code
- brick-generation-harness
default_hypothesis: Plausible, since the genuine client is used and the app never handles credentials, but Anthropic's text does not cover it; ask Anthropic for written approval before distributing.
decider: Anthropic (approval), then the user
blocks:
- dec-two-generation-backends
---

The user's preferred setup (2026-12-03). The architecture is decided (dec-two-generation-backends); this question only gates enabling the Claude Code backend in a distributed release. Until then, Claude reaches OpenCode only through an API key, GitHub Copilot or OpenCode Zen.

Built on 2026-12-25 for the owner's own use: task-replace-the-chat-shell-with-assistant-ui.

2026-12-27: the form aimed at is code that each person installs at home (dec-publish-the-code-for-each-to-install), not a hosted app. To check against the terms in that form.

Resolved by the user on 2026-12-27 for v1: the texts neither name nor bar this form; the current setup is kept.
