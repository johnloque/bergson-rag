---
id: src-anthropic-terms-for-code-each-person-installs
type: source
title: Anthropic terms for code each person installs
summary: 'Read on 2026-12-27: own subscription in an unmodified Claude Code is not barred; code that calls
  the reader''s own install is not named.'
origin: external
kind: tool_doc
access: https://code.claude.com/docs/en/legal-and-compliance ; https://code.claude.com/docs/en/headless
  ; https://www.anthropic.com/legal/consumer-terms ; https://www.anthropic.com/legal/commercial-terms
consulted_on: 2026-12-27
entities:
- stack-claude-code
- brick-generation-harness
---

Read at the source, page by page.

- For: the restrictions do not "prevent an end user from signing in to the unmodified Claude Code binary with
  their own Claude subscription" (legal page).
- Against: developers building products "should use API key authentication"; no Claude.ai login offered in a
  third-party app, no request routed through plan credentials on behalf of users (legal page).
- Consumer terms: no access by script, unless by API key or "where we otherwise explicitly permit it"; `claude -p` is
  documented and draws from the plan.
- Unclear: whether an unpaid author of public code must accept the commercial terms.
- `--bare` "will become the default for `-p` in a future release"; it does not use the subscription login (headless page).
