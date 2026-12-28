---
id: exp-installation-from-a-fresh-copy
type: experiment
title: Installation from a fresh copy
summary: 'README alone: the search works, the chat has no agent. Five blockers; the index takes 45 min
  to build and 1 s to restore from a 33 MB snapshot.'
status: done
created: &id001 2026-12-28
updated: *id001
verified: checked
verified_on: 2026-12-28
entities:
- brick-generation-harness
- brick-frontend
- brick-mcp-server
- ms-phase8-interface
sources:
- src-user-direction-on-the-installation
tests:
- dec-publish-the-code-for-each-to-install
verdict: Not installable with the README alone; possible with a frozen index and one native path.
decides:
- dec-install-from-a-frozen-index
---

Clone of main (9523950) in `~/essai-installation-bergson`, other ports, 2026-12-27 and 28, M1 Pro 16 GB, memory
already full. The owner's index, conversations and inquiries were identical before and after. No question was sent.

Blockers, in order:

1. `docker-compose.yml` requires a `.env` that nothing mentions; an empty one is enough.
2. The chat runs in a container without Claude Code: "Aucun agent n'est réglé pour répondre ici".
3. The README omits `make mcp` and `make build-vectors`.
4. The documented `uvicorn ...` is not found: it needs `uv run`.
5. The API then refuses the installed page: only port 5173 is allowed unless `CORS_ORIGINS` is set.

Also: Claude Code is not listed as a prerequisite; the native model service serves only the Docker path, is useless to the
chat and listens on 0.0.0.0; ports are fixed; `scripts/build_index.py` ignores `QDRANT_URL`.

Measured: libraries 624 s, index 2,675 s (memory saturated), lexicon 4 s, word vectors 19 s, search server 6.2 GB,
about 15 GB of disk. The models (same revisions) and the fastText file (same size) were copied from the owner's disk,
their download was not tried. The page was checked by requests, not opened in a browser.

Frozen index: the Qdrant snapshot weighs 33 MB, is restored in 1 s, and its points, payloads and vectors are identical to those built,
and to the owner's index. With `data/processed`, the archive weighs 130 MB.
