# SCHEMA

Single source of truth for the memory ontology and for the header (YAML front matter) of every file type.
The scripts in `.hooks/` read the YAML block below. Edit it only through the maintenance workflow
(schema changes are proposed to the user and validated before being applied).

Everything is written in English. Identifiers are lowercase ASCII, words separated by `-`.

## Layout

```
brain/
  AGENTS.md  SCHEMA.md  PROJECT.md  HOT.md
  INDEX.md ROADMAP.md BACKLOG.md      generated, never edited by hand
  journal/YYYY/MM/YYYY-MM-DD.md       append-only history, one file per day
  wiki/registries/<registry>.md       declaration of every entity, one file per entity type
  wiki/sources/<src-id>.md            one note per document
  wiki/tasks/<task-id>.md             one file per task
  wiki/[<theme>/...]/<note-id>.md     thematic notes (file name = note id); a note lives in exactly one folder
  deliverables/                       outputs produced on request, derived, not checked
  .hooks/                             check and generation scripts
```

## Concepts

- **Entities** are declared once, in a registry, and referenced by id everywhere else. A notable entity can
  also be described by a note when there is enough to say; otherwise the registry entry is its only trace.
- **Notes** are thematic. They mention entities in their header (`entities`), which is what links them.
- **References are always by id, never by path**, so moving a note into a theme folder breaks nothing.
- Every claim has a trace: a note lists `sources`, or is marked `verified: unchecked`.
- Knowledge imported from the agent's own memory (Claude Code auto-memory) cites a source of kind `agent_memory`
  and stays `verified: partial` until checked against the repository.
- Nothing is deleted. A decision or rule that stops being valid is superseded, retired or abandoned.

## Machine-readable schema

<!-- schema:begin -->
```yaml
version: 2

limits:
  title_max: 80
  summary_max: 160
  note_body_max_lines: 60
  hot_max_lines: 60
  hot_refresh_changes: 5

staleness_days:
  decision_proposed: 30
  question_open: 60
  limitation_open: 90

reorg:
  min_notes_per_theme: 5

candidates:
  min_shared_entities: 2

common_entity:
  id: {kind: id, required: true}
  name: {kind: str, required: true}
  summary: {kind: str, required: true, max_key: summary_max}
  status: {kind: str, required: true}

entity_types:
  brick:
    id_prefix: brick
    registry: bricks
    statuses: [planned, in_progress, operational, retired]
    fields:
      code_paths: {kind: list}
      implemented_by: {kind: refs, targets: [stack_item]}
      depends_on: {kind: refs, targets: [brick]}
  stack_item:
    id_prefix: stack
    registry: stack-items
    statuses: [candidate, selected, rejected, retired]
    fields:
      nature: {kind: enum, values: [tool, library, model], required: true}
      version: {kind: str}
      license: {kind: str}
  concept:
    id_prefix: concept
    registry: concepts
    statuses: [active, obsolete]
    fields:
      aliases: {kind: list}
      used_by: {kind: refs, targets: [brick]}
      defined_in: {kind: refs, targets: [source]}
  milestone:
    id_prefix: ms
    registry: milestones
    statuses: [upcoming, in_progress, reached, dropped]
    fields:
      success_criterion: {kind: str, required: true}
      target_date: {kind: date}
      effort_days: {kind: str}
      depends_on: {kind: refs, targets: [milestone]}
      delivers: {kind: refs, targets: [brick]}

common_note:
  id: {kind: id, required: true}
  type: {kind: str, required: true}
  title: {kind: str, required: true, max_key: title_max}
  summary: {kind: str, required: true, max_key: summary_max}
  status: {kind: str, required: true}
  created: {kind: date, required: true}
  updated: {kind: date, required: true}
  verified: {kind: enum, values: [checked, partial, unchecked], required: true}
  verified_on: {kind: date, required_when: {verified: [checked, partial]}}
  entities: {kind: refs, targets: [entity], required: true}
  sources: {kind: refs, targets: [source], required: true}

note_types:
  decision:
    id_prefix: dec
    statuses: [proposed, active, superseded, abandoned]
    fields:
      decided_on: {kind: date, required_when: {status: [active, superseded]}}
      rejects: {kind: refs, targets: [brick, stack_item, concept]}
      rejected_options: {kind: list}
      no_alternative: {kind: bool}
      supersedes: {kind: refs, targets: [decision], max: 1}
      justified_by: {kind: refs, targets: [experiment, limitation, source]}
  experiment:
    id_prefix: exp
    statuses: [planned, done]
    fields:
      tests: {kind: refs, targets: [brick, stack_item, decision, rule]}
      verdict: {kind: str, required_when: {status: [done]}}
      decides: {kind: refs, targets: [decision, limitation, question, rule], min: 1, required_when: {status: [done]}}
  limitation:
    id_prefix: lim
    statuses: [open, treated, accepted]
    fields:
      affects: {kind: refs, targets: [brick, stack_item], min: 1, required: true}
      severity: {kind: enum, values: [low, medium, high], required: true}
      origin: {kind: enum, values: [observed, inherited], required: true}
      revealed_by: {kind: refs, targets: [experiment, source]}
      treated_by: {kind: refs, targets: [decision, rule, milestone], min: 1, required_when: {status: [treated]}}
  question:
    id_prefix: q
    statuses: [open, resolved, void]
    fields:
      about: {kind: refs, targets: [brick, stack_item, concept, rule]}
      default_hypothesis: {kind: str}
      decider: {kind: str}
      blocks: {kind: refs, targets: [milestone, decision]}
      resolved_by: {kind: refs, targets: [decision], min: 1, required_when: {status: [resolved]}}
  rule:
    id_prefix: rule
    statuses: [active, suspended, retired]
    fields:
      severity: {kind: enum, values: [mandatory, recommended], required: true}
      verification: {kind: str, required_when: {status: [active]}}
      applies_to: {kind: refs, targets: [brick, stack_item, milestone, project], min: 1, required: true}
      derives_from: {kind: refs, targets: [decision, limitation, source], min: 1, required_when: {status: [active]}}
      supersedes: {kind: refs, targets: [rule], max: 1}

source:
  id_prefix: src
  fields:
    id: {kind: id, required: true}
    type: {kind: str, required: true}
    title: {kind: str, required: true, max_key: title_max}
    summary: {kind: str, required: true, max_key: summary_max}
    origin: {kind: enum, values: [external, internal, user], required: true}
    kind: {kind: enum, values: [document, article, repo, report, commit, conversation, tool_doc, agent_memory], required: true}
    access: {kind: str, required: true}
    consulted_on: {kind: date, required: true}
    entities: {kind: refs, targets: [entity], required: true}

task:
  id_prefix: task
  statuses: [todo, doing, done, dropped]
  fields:
    id: {kind: id, required: true}
    type: {kind: str, required: true}
    title: {kind: str, required: true, max_key: title_max}
    summary: {kind: str, required: true, max_key: summary_max}
    status: {kind: str, required: true}
    priority: {kind: enum, values: [p0, p1, p2, p3], required: true}
    milestone: {kind: refs, targets: [milestone], max: 1}
    depends_on: {kind: refs, targets: [task]}
    entities: {kind: refs, targets: [entity], required: true}
    created: {kind: date, required: true}
    updated: {kind: date, required: true}
    done_on: {kind: date, required_when: {status: [done]}}

journal:
  fields:
    type: {kind: str, required: true}
    date: {kind: date, required: true}
    touched: {kind: refs, targets: [any], required: true}

project:
  fields:
    type: {kind: str, required: true}
    name: {kind: str, required: true}
    goal: {kind: str, required: true}
    updated: {kind: date, required: true}

hot:
  fields:
    type: {kind: str, required: true}
    updated: {kind: date, required: true}
```
<!-- schema:end -->

## Checks enforced by the scripts

Structure and references (errors)

- Front matter parses, contains only known fields, required fields are present, enums and dates are valid.
- File name equals the id; ids are unique; the id prefix matches the type; the status is allowed for the type.
- Every referenced id exists and has an allowed target type.
- Entities cited through a typed field (`rejects`, `affects`, `applies_to`, ...) also appear in `entities`.
- A note has at least one source, or carries `verified: unchecked`.

Logical consistency (errors)

- `supersedes` links same-type notes, the target has the superseded/retired status, a superseded decision is
  superseded by something, and there is no cycle.
- An active decision does not reject a `selected` stack item or an `operational` brick.
- An operational brick is not implemented only by rejected or retired stack items.
- A task is not `done` while a dependency is open; a milestone is not `reached` while one of its tasks is open;
  no dependency cycle among tasks or milestones.
- A `resolved` question points to a decision that is active or superseded.
- Generated files (INDEX, ROADMAP, BACKLOG) match what the generator produces.

Warnings

- Entities never referenced, active rules applying to a retired entity, selected stack items without version or
  license, stale proposals (see `staleness_days`), notes or summaries beyond the size limits.
- An active decision that names no alternative: it needs `rejects` (entities), `rejected_options` (courses of
  action, in a few words each) or `no_alternative: true`.

Candidates for semantic review (reported by the deep level, resolved by the agent with the user)

- Pairs of active decisions or rules that share at least `candidates.min_shared_entities` entities and are not
  linked by `supersedes`. The script cannot judge whether they contradict each other; the agent reads both and
  reports a verdict, and the user decides.
