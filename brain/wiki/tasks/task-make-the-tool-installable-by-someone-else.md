---
id: task-make-the-tool-installable-by-someone-else
type: task
title: Make the tool installable by someone else
summary: From a fresh copy of the repository, another person installs the tool and gets a first inquiry
  with their own Claude Code, with the README alone.
status: doing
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

1. Done on 2026-12-27: Anthropic's terms read, dec-v1-calls-each-reader-s-own-claude-code.
2. Done on 2026-12-28: exp-installation-from-a-fresh-copy.
3. Measure search time and memory without a graphics card, before building the path.
4. One path of installation for Windows, macOS and Linux, from a frozen index: dec-install-from-a-frozen-index.
5. README rewritten for someone who is not a developer: what is needed added, what is not removed, what must be said to the readers.
6. Tried again from a fresh copy, and on Windows; then two or three people install it and ask their own questions.

Criterion proposed, to agree with the user: a person who does not know the project gets a first complete inquiry with the README alone.
Proposed on 2026-12-28, not yet confirmed: in less than 15 minutes, downloads not counted.
