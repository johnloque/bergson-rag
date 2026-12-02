# Workflows

Commands assume the project root as the working directory and the default folder name `brain`. `$SKILL` is the
folder containing this skill. After init, use the copies in `brain/.hooks/`. The scripts run through uv via their
shebang (PyYAML declared inline); without uv, install PyYAML and prefix them with `python3`.

## 1. Initialize

1. Confirm no `brain/` exists (init refuses otherwise). Read the README, the project's agent file
   (`AGENTS.md` / `CLAUDE.md`), roadmap and architecture docs, dependency files and the repo tree.
   **Establish the project's current direction before drafting anything.** Ask the user which documents state it
   (plans, audits, briefs, design notes, including untracked or work-in-progress ones), what status each has
   (adopted, proposal under review, superseded), and which older documents they replace. When documents disagree
   (an old roadmap and a newer plan), do not pick one silently: say what conflicts and let the user decide. A
   domain model described in the project's documents (for example an ontology of the corpus) is project content
   to record as decisions and sources, not a change to this memory's `SCHEMA.md`.
2. Run: `$SKILL/scripts/init_brain.py . --name "<name>" --goal "<one line>" [--install-git-hook]`.
3. Draft the **seed proposal** from what you read, as a table the user can edit:
   - entities by type (bricks = capabilities; stack_items = concrete tools with version and license read from the
     dependency files; concepts; milestones with success criterion and date if known);
   - a few notes: decisions already taken (with rejected alternatives), known limitations, open questions, rules;
   - sources: the documents you read, with `origin` (external, internal, user) and `kind`.
   Mark everything that comes from reading docs or conversation as `verified: partial` or `unchecked`. Do not
   fill a version or license you did not see.
   Respect the status of each document: what an adopted document decides becomes `active` decisions and rules;
   what a proposal suggests becomes `proposed` decisions, `open` questions (with its default hypotheses as
   `default_hypothesis`), `upcoming` milestones and `todo` tasks; a superseded document is only a `source`, and
   its plans do not become milestones. Claims the document itself marks as unverified stay `unchecked`.
4. After validation, create entities (`new.py entity <type> --name ... --summary ...`), sources, notes and tasks
   with `new.py`, then fill the `TODO` fields. Run `check.py --level full`; fix until clean.
5. Import the auto-memory (see "Two memories, one split" in `SKILL.md`):
   - `brain/.hooks/import_memory.py .` lists the entries with their auto-memory type and a suggested route
     (`import`, `source`, `review`, `keep`). Read every entry: the type is a hint, the content decides. A
     `feedback` entry about the project (a CI constraint, a tool's quirk, a procedure) is project knowledge; one
     about how to work with the user stays.
   - Propose a mapping table: entry -> note type(s), title, entities, and what stays in the auto-memory. One entry
     may give several notes (a decision and the limitation it accepts); several entries may merge into one note.
     Typical mapping: a result -> `experiment` (`decides` the decision or rule it led to); a choice or a scope
     restriction -> `decision` (alternatives that are not entities go in `rejected_options`); a known weakness or
     tool quirk -> `limitation` (its workaround in the body); a constraint or procedure to follow -> `rule`
     (`severity: recommended` for a procedure); a pointer to an external resource -> `source`.
   - After validation, create one source for the import: `new.py source --kind agent_memory --origin internal
     --title "Claude Code auto-memory import" --access "~/.claude/projects/<slug>/memory (imported YYYY-MM-DD)"`;
     its body lists each imported file name and the ids it became, so the provenance survives the removal of the
     files. Every imported note cites it and is `verified: partial`; move it to `checked` only for what you
     verified in the repository (a commit, a result file, a test).
   - Keep the facts, drop the narrative: branch names, run ids and commits stay only when they are the way to
     find the evidence. `[[links]]` between entries become `entities`, `decides`, `justified_by`, `supersedes`.
   - Run the full check. Then propose removing the imported entries from the auto-memory (their files and their
     `MEMORY.md` lines); remove them only after the user confirms. Entries kept stay untouched.
6. Wire the hooks: show `brain/.hooks/claude-settings.example.json`, and merge it into `.claude/settings.json`
   only with the user's approval. Verify the hook behaviour against the current Claude Code documentation.
7. Add to the project's agent file (create `CLAUDE.md` with the user's approval if the project has none): "At
   session start read `brain/HOT.md` and `brain/PROJECT.md`, find notes with `brain/.hooks/find.py`, and follow
   `brain/AGENTS.md`. Project knowledge goes to `brain/`, never to the auto-memory."
8. Offer a commit (never commit without being asked).

## 2. Enrich

Triggers: a decision is made, a spike finishes, a limitation shows up, a question is raised, a rule is stated,
a source is consulted, a task appears or changes state.

1. Classify with the type table in `SKILL.md`. Look for an existing note or entity to update instead of
   duplicating: `brain/.hooks/find.py <words>` with a few synonyms, `--ref <entity id>` for what already concerns
   the same entities, `--body` when the summaries say little. A note may not use your words: before creating,
   also skim the `INDEX.md` section of the target type. An entity with little to say gets a registry entry only.
2. Propose the change in a few lines: type, title, one-line summary, entities, sources, status, and for an update
   the old and new values. Wait for validation.
3. Write:
   - new entities first (`new.py entity ...`) so that notes can reference them;
   - the note (`new.py note <type> --title ... --summary ... --folder <theme or empty> --entities a,b --sources s`),
     then fill the type-specific fields and the body (a few lines);
   - a new `source` note for each document consulted that the note relies on (`new.py source ...`).
4. State changes:
   - decision: `proposed` -> `active` (set `decided_on`, list `rejects` or `no_alternative: true`); to replace one,
     create the new decision with `supersedes: [old]` and set the old to `superseded`;
   - experiment: set `done`, fill `verdict`, and list what it `decides`;
   - limitation: `open` -> `treated` (fill `treated_by`) or `accepted`;
   - question: `open` -> `resolved` (fill `resolved_by`) or `void`;
   - rule: `active` needs `verification`, `applies_to`, `derives_from`; retire or replace with `supersedes`;
   - task: `todo` -> `doing` -> `done` (set `done_on`); milestone `reached` only when its tasks are closed.
   Always update the `updated` date; set `verified` to `checked` (with `verified_on`) only for what you verified.
5. Journal: `brain/.hooks/new.py journal --text "<what changed>" --touched id1,id2` appends a dated bullet
   to today's `journal/YYYY/MM/YYYY-MM-DD.md` (created if absent) and merges the ids into its header.
6. `brain/.hooks/check.py --level fast --files <changed files>`. `new.py` regenerates INDEX/ROADMAP/BACKLOG
   itself; after editing a file with Write or Edit the hook does it, otherwise run `brain/.hooks/generate.py`.
   Report in two lines what changed.

## 3. End of session

1. Append any missing journal bullets.
2. Rewrite `brain/HOT.md` entirely (60 lines at most, no history): done this session, in progress, next step,
   open questions (ids), pointers to the notes to read first.
3. `brain/.hooks/generate.py` then `brain/.hooks/check.py --level full`.

## 4. Maintain

Run periodically or when asked: `brain/.hooks/check.py --level deep`. Maintenance is the one workflow that reads
`INDEX.md` in full: duplicates and drift only show when everything is seen side by side.

1. **Errors**: fix each (they are structural or logical). Do not edit the schema to make an error disappear.
2. **Warnings**: orphan entities (link them, or propose retiring them), stale proposals and questions (ask the user
   to decide, update or close), size limits (tighten the note), missing versions or licenses (verify and fill, or
   mark unverified).
3. **Contradiction candidates** (`CAND`): for each pair, read both notes. Report a verdict per pair:
   `contradiction`, `compatible`, or `needs the user`, with the two statements quoted briefly. For a real
   contradiction propose the resolution (supersede one, narrow the scope of one, retire a rule) and apply it only
   after the user decides. Also scan for a claim in prose that conflicts with a registry field (a version, a status).
4. **Duplicates and drift**: notes that say the same thing (merge by superseding), summaries that no longer match
   the body, `PROJECT.md` out of date.
5. Record the maintenance in the journal; regenerate; run the full check.

## 5. Reorganize themes

Notes start at `wiki/` root. When enough accumulate, group them by theme.

1. `brain/.hooks/reorg.py suggest` lists bricks that appear in at least `reorg.min_notes_per_theme` root
   notes. Treat it as a hint: read the notes, then choose theme names yourself (retrieval/, generation/,
   evaluation/, frontend/, ... more specific as the memory grows; nesting is allowed such as retrieval/dense/).
2. Each note goes in exactly one folder: its main theme. Leave a note at the root if no theme fits. Do not create
   a folder for fewer notes than the threshold. Registries, sources and tasks never move.
3. Write the plan (`plan.yaml`): `moves: [{id: <note id>, to: <folder>}]`. Show the user the folders and the notes
   in each. Run `brain/.hooks/reorg.py apply plan.yaml` (dry run), then with `--apply` after validation.
4. The script moves files (`git mv` when possible), regenerates INDEX and runs the full check. References are by
   id, so nothing else changes. Make it a single commit if the user asks for one; add a journal entry.
5. Later, if a theme folder grows large, propose a sub-theme the same way; if it shrinks below the threshold,
   propose merging it back.

## 6. Change the schema

Only on the user's request or after a validated proposal: edit the YAML block in `brain/SCHEMA.md`, run
`check.py --level full` to list the affected files, migrate them, record the change in the journal. Note that
the skill's `references/schema.md` is the template for new projects, not for existing ones.

## 7. Upgrade the scripts

After the skill's scripts changed: `$SKILL/scripts/init_brain.py . --upgrade-hooks`. It re-copies the scripts,
hook wrappers and settings example into `brain/.hooks/`, refreshes the git pre-commit hook if it is the skill's,
regenerates and runs the full check. It never touches the notes, `SCHEMA.md` or `AGENTS.md`; when the skill's
templates differ from them it says so: show the user the differences, and migrate the schema through workflow 6.
If the settings example changed (new hook), propose merging it into `.claude/settings.json`.
