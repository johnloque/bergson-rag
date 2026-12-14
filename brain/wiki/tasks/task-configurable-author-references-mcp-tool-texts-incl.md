---
id: task-configurable-author-references-mcp-tool-texts-incl
type: task
title: Configurable author references, MCP tool texts included
summary: Author name, works and specificities come from the corpus configuration, including MCP tool names
  and descriptions.
status: dropped
priority: p2
created: 2026-12-11
updated: 2026-12-14
entities:
- concept-mediatheque
---

Covers the MCP server instructions, tool names and descriptions (dec-mcp-exposure) and the Bergson-specific parts of the dissect skill (dec-dissect-skill). Rerun S11 variant D afterwards to check that nothing is lost (dec-retrieval-engine-reusable-for-the-whole-media-libr).

2026-12-11: the skill part is done, the skill names no author (dec-dissect-skill, S11 variant E); MCP texts remain.

2026-12-14 (user): dropped as a separate task. The skill is author-agnostic; the MCP texts that still name Bergson (server name, instructions, citation, search description in src/mcp_server/main.py) move to task-per-corpus-configuration-layer.
