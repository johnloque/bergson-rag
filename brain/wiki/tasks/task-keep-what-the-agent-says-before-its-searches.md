---
id: task-keep-what-the-agent-says-before-its-searches
type: task
title: Keep what the agent says before its searches
summary: The sentence the agent writes before a call disappears once the answer comes; it must stay in
  the thread.
status: done
done_on: 2026-12-26
priority: p1
created: &id001 2026-12-26
updated: *id001
entities:
- brick-frontend
- brick-http-api
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Asked in src-user-direction-after-trying-the-chat (5).

Cause: a text followed by a call goes to the `saying` field of the reflection, which `_settle` (src/api/runs.py) empties once the answer is there. In /c/4, "Vas-y, je fouille le bac à légumes." and "Pas à ma connaissance, mais je vérifie dans les textes." were lost this way.

Proposed: keep each of these sentences as a text of its own, in its place before the reflection, saved with the message. The two lost ones are still in the Claude Code session (~/.claude/projects, 9a2266bd) and could be put back in /c/4.

To watch: the final answer must still be told from what precedes it (`write_text` writes in the first text part it finds).

Built on 2026-12-26: a part `said` in the message, at its place, told apart from the answer. The two lost sentences are back in /c/4 (copy of the base before the change: data/backups/app-2026-12-26.db). Checked with the fake agent, not with a paid session.
