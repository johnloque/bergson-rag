---
id: src-spike-s5-measurements
type: source
title: Spike S5 measurements
summary: Rankings and latency over both MCP transports, two Claude Code questions, key sentences kept by each way
  of cutting long passages.
origin: internal
kind: report
access: eval/scripts/check_mcp.py for rankings and latency; the other measurements were run in the session of 2026-12-07,
  scripts not kept
consulted_on: 2026-12-07
entities:
- brick-mcp-server
- stack-mcp-python-sdk
- stack-claude-code
---

Machine: M1 Pro, 16 GB.

- 8 questions: the top 10 is identical to direct engine calls over stdio and streamable HTTP. `search` median 2.8 s, max 4.1 s; first call 10 to 14 s; `read_span` about 25 ms.
- Claude Code 2.1.337 (Opus 5.5), only the two tools allowed. Two questions, one of them a trap about computers, repeated while the result format changed: every cited id had been returned and every Bergson quote was verbatim; on the trap it said Bergson says nothing. A last request checked that it reads on with `read_span` past 800 words.
- Passage length in words: median 217, 80% at most 400, 97% at most 800, maximum 2,279.
- Key sentence kept, 54 passages over 400 words with one sentence picked by the agent: see dec-whole-passages.
