---
name: engramm
description: Initialize, enrich and maintain a project's memory in a brain/ folder (typed Markdown wiki with entity registries, tasks, sources, daily journal, generated index and roadmap, check hooks), and import project knowledge from Claude Code's auto-memory into it. Use when the user asks to set up a project memory or second brain, to record a decision, experiment, limitation, question, rule, task or source, to rewrite HOT.md at the end of a session, to check, clean up, deduplicate or reorganize the memory, to upgrade its scripts, or whenever the working repo contains a brain/ folder.
---

# Engramm

A small, strict, typed knowledge base the agent keeps for a project. Files are the source of truth; scripts
guarantee structure; the agent supplies judgement; the user validates what enters.

If the repo has `brain/`, read `brain/AGENTS.md` first (common rules) and follow it. The scripts live in
`brain/.hooks/` (copied there by init). Use them instead of writing ids, headers or indexes by hand.

The scripts need PyYAML. Each one declares it inline (PEP 723) and runs through uv via its shebang: call them
directly (`brain/.hooks/check.py ...`). Without uv, install PyYAML and prefix the commands with `python3`.

## Layout in one glance

`HOT.md` recent context, `PROJECT.md` project card, `SCHEMA.md` ontology and headers (machine-readable),
`INDEX.md` / `ROADMAP.md` / `BACKLOG.md` generated (never edit), `journal/YYYY/MM/YYYY-MM-DD.md` history,
`wiki/registries/` entity declarations, `wiki/sources/`, `wiki/tasks/`, thematic notes in `wiki/` (themes emerge
through maintenance). Details and the full ontology: `brain/SCHEMA.md`.

To find something, use `.hooks/find.py` (words, `--type`, `--status`, `--ref <id>`, `--folder`, `--body`) rather
than loading `INDEX.md`; the index stays the overview for humans, for duplicate checks and for maintenance.

## Which type for what

| What happened | Record as |
|---|---|
| A choice was made (with alternatives) | `decision` note |
| A spike or ablation produced a result that decides something | `experiment` note |
| A built-in weakness of a brick or tool was found | `limitation` note |
| Something is unknown and blocks or shapes work | `question` note |
| A durable requirement must be respected, with a way to verify it | `rule` note |
| A capability, tool, notion or jalon exists | entity in a registry (brick, stack_item, concept, milestone); add a note only if there is enough to say |
| A document, tool page, report, conversation was consulted | `source` |
| Work to do | `task` |

## Two memories, one split

Claude Code also keeps an auto-memory (`~/.claude/projects/<project>/memory/`). Once `brain/` exists:

- **`brain/`** holds the project's knowledge: decisions, results, limitations, rules, procedures, references. It is
  versioned with the code and shared.
- **The auto-memory** holds only how to work with the user: who they are, their preferences, feedback about the
  collaboration itself.

A project fact never goes to the auto-memory, even when the harness suggests saving it there: record it in
`brain/` through the enrich workflow. Init imports what the auto-memory already holds (workflow 1, step 5).

## Workflows (steps in `references/workflows.md`)

1. **Initialize**: run `scripts/init_brain.py`, read the project, establish with the user which documents state
   its current direction and their status, propose the seed content, write it after the user validates, import the auto-memory's project knowledge, wire the hooks, add the session-start pointer.
2. **Enrich**: classify, look for an existing note or entity first, propose the change, write with
   `.hooks/new.py` after validation, link entities and sources, append to the journal, run the fast check.
3. **End of session**: rewrite `HOT.md` (60 lines at most), journal, full check.
4. **Maintain**: `check.py --level deep`; fix errors; triage warnings; review contradiction candidates by
   reading both notes; tighten verbose notes; close or update stale items. The user decides anything contested.
5. **Reorganize**: `reorg.py suggest`, propose theme folders, show the plan, apply after validation in one commit.
6. **Change the schema** on request, then migrate the notes.
7. **Upgrade the scripts**: `scripts/init_brain.py . --upgrade-hooks` after the skill changed.

## Rules that never bend

- Propose, then write: the user validates additions and changes (small fixes to your own fresh note excepted).
- Every claim has a trace (`sources`) or is marked `verified: unchecked`. Never invent a fact, version, number or license.
- Short: one-line summaries, one idea per note, few lines of body, no restating of code or documentation.
- References by id, never by path. List every mentioned entity in `entities`.
- Never delete: supersede, retire, close, treat. Never edit generated files.
- A failing check means an inconsistent memory: fix the notes, do not bypass or loosen the check.
- Contradictions a script cannot decide are yours to examine and the user's to settle; say which notes conflict
  and why, propose a resolution, do not apply it silently.
- Everything in the memory is in English; ids are lowercase ASCII with hyphens.

## Hooks

- `claude_post_write.py` (PostToolUse on Write and Edit): fast check of the written memory file, then
  regeneration. Files created through Bash with `new.py` do not trigger it, so `new.py` regenerates itself.
- `claude_stop_hot.py` (Stop): the Stop event fires after every turn, so the hook asks for a HOT.md rewrite only
  once `limits.hot_refresh_changes` files changed since HOT.md was last written.
- `claude_session_start.py` (SessionStart): reports memory changes that HOT.md does not reflect yet, so the next
  session catches up from the journal.
- `git_pre_commit.sh`: full check before each commit; it skips with a warning when neither uv nor PyYAML is
  available instead of blocking every commit.

The Claude Code wrappers follow the hook payload and exit-code behaviour as documented at the time of writing;
verify them against the current documentation after install. The git hook and `check.py` work without Claude Code.
