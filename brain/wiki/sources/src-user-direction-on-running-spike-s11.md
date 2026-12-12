---
id: src-user-direction-on-running-spike-s11
type: source
title: User direction on running spike S11
summary: 'Conversation of 2026-12-10: isolated claude -p agents, Sonnet 5.5, call log in the MCP server,
  no blind judgement, run before the tool docs.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-10
consulted_on: 2026-12-10
entities:
- brick-generation-harness
- brick-mcp-server
- stack-claude-code
---


- After merging PR #88, the user said they will work on their blind grades and cannot also review the ontology; asked which questions must be settled before S11.
- Approved running each agent as a fresh `claude -p` session limited to the bergson MCP tools, with no file access, so it cannot read the expected passages; Claude, who has seen the question set, does not play the agent.
- Chose Sonnet 5.5 for the agent runs.
- Dropped the optional blind judgement of D against A: S11 is judged on retrieval metrics only.
- Agreed to run S11 without waiting for the tool docs task (path to each passage, affinity charts).
- Did not object to a minimal JSONL call log in the MCP server, proposed in place of the phase 4 tracing, and said to go ahead with S11.
- Asked to rebase the S11 branch on main after the merge of #88.
- Agreed to replace the S11 threshold, unreachable on recall@10 (A finds 35 of 36), by the phase 5 criterion: +0.05 nDCG@10 or +2 questions on the share of expected passages found, at most 1 question lost on recall@10.
- Stashed the S11 work to annotate eval/judgments_blind1.md on feat/pooled-judgments; S11 went on in a separate worktree.
