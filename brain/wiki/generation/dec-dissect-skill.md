---
id: dec-dissect-skill
type: decision
title: Answer method as one agent skill for every backend
summary: A single SKILL.md (/dissect) holds the philosophy-teacher answer method; Claude Code, OpenCode
  and the app all invoke it explicitly.
status: active
decided_on: 2026-12-04
created: &id001 2026-12-04
updated: 2026-12-21
verified: unchecked
entities:
- brick-generation-harness
- stack-opencode
- stack-claude-code
- brick-mcp-server
sources:
- src-user-direction-2026-12-04
- src-user-direction-on-the-dissect-skill-draft
- src-opencode-docs-skills-agents
- src-claude-code-docs-slash-commands
- src-user-direction-on-simplifying-the-dissect-skill
- src-user-direction-on-a-reusable-engine-for-the-media
- src-user-direction-on-ending-line-by-line-review
rejected_options:
- method duplicated as an OpenCode agent system prompt
- method published as an MCP prompt
---

## Context

The service has no LLM, so the way of reasoning lives on the agent side. OpenCode reads `.claude/skills/<id>/SKILL.md` as well as its own folders (src-opencode-docs-skills-agents).

## Choice

One `.claude/skills/dissect/SKILL.md` in the repo: triage the question, reformulate it in Bergson's vocabulary (lookup_terms) while keeping the user's wording, make implications explicit, assess scope, find tensions, choose retrieval channels, select evidence, structure the answer. The app invokes it explicitly (`@dissect` for OpenCode, `/dissect` for Claude Code). A dedicated OpenCode agent only restricts tools to the MCP server; Claude Code uses `--allowedTools`.

## Alternatives

A system prompt in an OpenCode agent duplicates the method; an MCP prompt adds nothing over the skill.

## Consequences

Sending `@dissect` through the OpenCode server API or SDK is unverified (spike S8). Skill steps are measured from MCP call traces; answer quality depends on q-judge-value-with-agent.

## Draft of 2026-12-09

First `.claude/skills/dissect/SKILL.md`, not yet run. It names the tools it may use and calls only those the agent has: the skill says when a kind of tool helps, the tool's description says how, so lookup_terms and later tools need no rewrite. Choosing channels reduces to `search` until then. Reading rules from the history of philosophy: who speaks, place in the argument, sense from the texts, notions read in order of publication, implicit interlocutors and background given as context and never as evidence that Bergson discusses an author, no anachronism, tensions stated. The answer ends with the path to each passage kept: the query that found it, and the notion or school when another tool led there (src-gueroult-structural-method-in-history-of-philosoph, src-skinner-1969-meaning-and-understanding-in-the-hist, src-deleuze-1966-bergsonism-rules-of-the-method, src-method-of-the-explication-de-texte).

## Revision of 2026-12-11

After exp-s11-agent-query-strategy (one step of sub-questions does as well as iterating), the skill searches the question as typed, then runs one pass of 0 to 4 sub-questions, at most 5 searches, with no further round. Reading rules kept. It names no author, works or language: the corpus tools give them (dec-retrieval-engine-reusable-for-the-whole-media-libr). The first version is frozen in eval/s11/dissect_v1.md for S11 variant D (src-user-direction-on-simplifying-the-dissect-skill). Then (S11 variant G): passages are chosen by selection rules, ranked by how directly each alone answers, and listed before the answer, which cites them in the order of its argument; v2 frozen in eval/s11/dissect_v2.md.

2026-12-16: reading rule added on images and style (gather, sort by what each makes grasped, analyse a few from their quotes), suggested by the user. Not measured; the S11 scores are for the version without it.

2026-12-21: the current version is v4, kept after the comparison with v3 (dec-keep-dissect-v4-for-its-trace).
