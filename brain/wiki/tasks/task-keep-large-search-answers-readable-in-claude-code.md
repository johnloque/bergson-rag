---
id: task-keep-large-search-answers-readable-in-claude-code
type: task
title: Keep large search answers readable in Claude Code
summary: A search of four queries (56.9 KB) reached the isolated agent as a 2 KB preview; fix it before
  the comparison with dissect v3.
status: done
done_on: 2026-12-21
priority: p1
created: &id001 2026-12-19
updated: 2026-12-21
entities:
- brick-mcp-server
- brick-generation-harness
- ms-phase7-agent-harness
milestone:
- ms-phase7-agent-harness
---

Seen in exp-c01-rerun-with-the-harness-tools: two searches of four queries, 24 and 20 passages asked, 56.9 KB each, were saved to a file and replaced by a 2 KB preview; an agent without built-in tools cannot open that file. A search of one query (24.5 KB) went through. The skill asks for grouped queries, so it runs into this limit.

To find out first: the exact limit and whether the server or the client can raise it; otherwise fewer passages per answer. Done when a search of four queries, k=10, reaches an isolated `claude -p` session whole. C01 is not rerun for this.

2026-12-21, done: Claude Code 2.1.353 passes 45,000 characters and cuts 52,000; a tool that declares `anthropic/maxResultSizeChars` in its `_meta` passes 200,000 (dummy server). search declares 250,000. Checked on the real server in an isolated `claude -p`: four queries, k=10, 39 passages, 104,285 characters, whole. This also removes the case where text_in points to a text the agent only saw as a preview.
