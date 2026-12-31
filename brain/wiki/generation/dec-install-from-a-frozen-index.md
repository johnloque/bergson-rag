---
id: dec-install-from-a-frozen-index
type: decision
title: Install from a frozen index on Windows, macOS and Linux
summary: Readers download a ready-made index instead of building it; the installation must also work on
  Windows, so without make, bash or, if confirmed, Docker.
status: active
created: &id001 2026-12-28
updated: *id001
verified: unchecked
entities:
- brick-generation-harness
- brick-frontend
- brick-mcp-server
- ms-phase8-interface
sources:
- src-user-direction-on-the-installation
- src-anthropic-terms-for-code-each-person-installs
decided_on: 2026-12-28
rejected_options:
- each reader builds the index (45 min measured, a 1.3 GB file more)
- the chat in Docker (Claude Code is not there)
justified_by:
- exp-installation-from-a-fresh-copy
---

Decided by the user on 2026-12-28: a frozen index to download, and an installation open to Windows. The rest of this note
is the means proposed by the agent, to confirm by trying.

- Archive attached to a GitHub release: Qdrant snapshot, `data/processed`, page already built; checksum verified; rebuilt when the
  texts, the ingestion or a model revision change. The fastText vectors derive from a CC BY-SA 3.0 file: credit it, same license.
- No Docker for the reader: Qdrant 1.19.0 publishes a program of its own (about 30 MB) for Windows x64, macOS and Linux.
- No make nor bash: one Python command run by `uv`, with install, start and stop. The API serves the page: one address, no CORS.
- Prerequisites left: `uv`, and Claude Code signed in. The repository can be downloaded as a ZIP, without git.

The command was named `outil.py` until 2026-12-29; renamed `bergson.py` by the user, too vague a name for a public tool; commands kept in French.

Built on 2026-12-28 after the user accepted the plan: `uv run bergson.py installer | lancer | arreter`, see
exp-one-path-without-a-graphics-card. Accepted with it: 15 minutes for a first inquiry with the README alone, downloads not
counted; 16 GB advised, a warning below; Intel Macs left out (no torch 2.13 for them).

On Windows a job object ends the inquiry with its guard; tried on GitHub's machines. Windows may also need
Microsoft's Visual C++ Redistributable, which the installation checks.
