---
id: exp-one-path-without-a-graphics-card
type: experiment
title: Installation in one path, without a graphics card
summary: 14 searches of a past inquiry take 163 s on the processor alone, same passages; one path installs
  and plays an inquiry on Windows, Linux and a Mac.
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
- dec-install-from-a-frozen-index
decides:
- dec-install-from-a-frozen-index
verdict: Fast enough without a graphics card on an M1 Pro; the path works on the three systems with the fake Claude; no real inquiry yet.
---

M1 Pro 16 GB, 2026-12-28, low power mode, battery nearly empty, memory full: the times are rather pessimistic for this machine.

Speed, the searches of trace t-20261225-fa40d2ae replayed with the graphics card turned off: 14 searches in 163 s (88 s in
the original run), median 11 s, max 17 s, the same passages in the same order. `sort_uses` 8 s, the other lexical tools under
1 s. Two threads in place of six change little. Whole inquiry: about 6 min, an estimate (3 min of searches, some 3 min of
Claude as in past inquiries). Private memory 1.1 GB plus 4.3 GB of model files; 6.7 GB in all with the graphics card.

Claude Code (2.1.358, against a fake local model) waits 75 s for an answer without any setting.

Path (`outil.py`) from a fresh copy: about 10 min with 4.6 GB of models downloaded at 6 MB/s, libraries already in uv's cache;
6.6 GB on disk. `scripts/try_installation.py` passes: page, answer, cited passage, tree, inquiry ended when the page is killed or
the tool stopped, port taken, ports closed to the network. Page looked at in Chrome. The owner's data identical before and after.

GitHub's machines (runs 52337364577 and 52345720982, 4 processors, no graphics card), real downloads: a search takes 20 s on Linux,
29 to 32 s on Windows, four at once 94 s and 132 s; 8 to 11 min estimated for an inquiry of 14 searches. The whole trial passes on
both, the inquiry ended on Windows even when the page is killed. One fault found on Windows: a port is freed a moment after the
stop; the tool now waits for it. Claude Code also waits 132 s for an answer, without putting the call in the background.
Installing again over an installation with another archive replaces texts and page and keeps the conversations (Mac).

Not proven: a reader's own PC, a Windows without Visual C++ (GitHub's have it), 8 GB of memory, the check of the sign-in by a person who has none, a real inquiry
through this path, a reader alone with the README.
