---
id: src-user-direction-on-the-typology-of-queries
type: source
title: User direction on the typology of queries
summary: 'Conversation of 2026-12-17: nine query types, a graph of dependencies between types that shapes
  the question tree, its depth and its budget.'
origin: user
kind: conversation
access: Claude Code session, 2026-12-17
consulted_on: 2026-12-17
entities:
- brick-generation-harness
---


- Shown a draft of eight query types with the tools of each.
- Added two kinds of question: a bibliographic fact (« de quelle année date le livre qui traite du problème du corps et de l'esprit ? »), folded into locating; qualifying a notion (« comment Bergson restitue-t-il la notion de mouvement inhérente au vivant ? »), a type of its own.
- Only the locating type needs no loop; defining a term needs one.
- Proposed a graph of dependencies between types: a complex question instantiates a question tree shaped by this graph, which sets the depth of the loop and the budget.
- Agreed with Claude's precautions: no type unfolded twice on one path, depth capped, the graph gives the starting tree and the readings may reshape it, the chosen type shown at the head of the trace.
- Asked to record this and to unfold the trees of the ten S9 questions on paper, to judge them.
- Judged the ten trees very relevant overall (eval/harness/typology_trees.md).
- Beta of the app: the tree is built level by level, the calls of each question steering the questions of the next level; a hard limit, 40 calls for instance, only ensures that it stops.
- Production, once enough data on tree structures, numbers of calls and user satisfaction: an a priori structure and a budget (about 20 calls) under which the agent prunes the tree case by case before launching the questions.
- The counter-check can be inserted in any node at the agent's request: unlimited in beta, constrained in production.
- Agreed to Claude's additions: a natural stop besides the limit, a light satisfaction signal, at least one counter-check per tree in beta.
