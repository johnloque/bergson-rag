---
id: dec-query-typology-graph
type: decision
title: Nine query types linked by a graph of dependencies
summary: Queries get one of nine types linked by a graph of dependencies; unfolding it gives the skeleton of the
  question tree, its depth and its budget.
status: active
created: &id001 2026-12-17
updated: *id001
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-generation-harness
- brick-mcp-server
sources:
- src-user-direction-on-the-typology-of-queries
- src-user-direction-on-the-dissect-v4-run-on-c01
rejected_options:
- a budget left to the agent's judgement (agents misjudge effort, src-anthropic-2025-multi-agent-research-system)
- a fixed tree per type, never reshaped by the readings
---

## Choice

| # | Type | Calls on | Main tools |
|---|---|---|---|
| 1 | Locate a passage, a work or a bibliographic fact | none | search, read_span, list_works |
| 2 | Define a term | 1 | sort_uses, search |
| 3 | Qualify a notion (how Bergson renders it: images, attributes, neighbours) | 2, 6 | lexical field from a concept, search |
| 4 | Follow a notion across works | 2, once per work | lexical_field, uses_by_work, sort_uses, search by work |
| 5 | Relate two notions | 2 for each, 4 if the period matters | co-occurrence, lexical fields |
| 6 | Follow an image | 1, 3 | lexical field from an image, co-occurrence |
| 7 | Reconstruct a problem or an argument | 5, 2 | query-time extraction |
| 8 | Confront another author or a doctrine | 7, 1 | search with names, `attribue` and `critique` |
| 9 | Transpose | 2 through lexical_field, 5, 7 | lexical_field from a term (absorbs lookup_terms, 2026-12-18) |

- Only type 1 runs without a loop; it reports an ambiguity when it sees one.
- A question gets one or more types. Unfolding the graph from them gives the skeleton of the question tree (dec-query-time-reasoning-graph), with sub-questions proper to the question; its size sets the depth of the loop and the budget.
- The graph says which types a node may open, not that it must open them all: the agent opens a child only when the sub-question needs it. A notion already defined elsewhere in the tree is not defined again.
- A type 4 node opens one child per work where the notion appears, not only the works the question names, found from the first reading or from a word-uses-by-work tool (user, 2026-12-17, after C01 missed Les Deux Sources).
- Default order of tools for type 4, not an obligation (user, 2026-12-18): `lexical_field` (the agent keeps two to four words that say the notion), `uses_by_work` on each (which works to open), `sort_uses` when a word seems to change sense between works, then `search` in each work kept, and reading. A question about one precise word may start at `uses_by_work`.
- The graph has cycles (3 and 6; 2 and 5): a type already on a path is not unfolded again, and depth is capped.
- The skeleton is a start: readings may redirect, merge or split questions, within a limit; each change is written in the trace.
- The chosen types head the trace, so that the user can correct them.

## Consequences

The user judged the trees of the ten S9 questions very relevant (eval/harness/typology_trees.md). How the tree is built and bounded: dec-tree-building-beta-then-planned.
