---
id: task-make-the-tool-installable-by-someone-else
type: task
title: Make the tool installable by someone else
summary: From a fresh copy of the repository, another person installs the tool and gets a first inquiry
  with their own Claude Code, with the README alone.
status: todo
priority: p1
created: &id001 2026-12-27
updated: *id001
entities:
- brick-generation-harness
- brick-frontend
- brick-mcp-server
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Follows from dec-publish-the-code-for-each-to-install. The repository is already public, under the MIT license.

Seen on 2026-12-27 by reading the files, not tried:

- the README describes the project of early December (status, limitations, « Running the current v0 »);
- `make quickstart` starts neither the MCP server (`make mcp`) nor the word vectors (`make build-vectors`) that the inquiry needs;
- it starts the API in Docker, whose image does not install Claude Code: the chat would have no agent to call.

To do:

1. Read Anthropic's terms for this form of publication (q-claude-code-local-invocation).
2. Install from a fresh copy, in another folder and on other ports, and note each step that fails, the time, the disk and memory needed.
3. One path of installation, then a README for someone who is not a developer, with what must be said to the readers.
4. Two or three people install it and ask their own questions.

Criterion proposed, to agree with the user: a person who does not know the project gets a first complete inquiry with the README alone.
