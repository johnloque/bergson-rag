---
id: task-charts-of-the-lexical-tools
type: task
title: Charts of the lexical tools
summary: Specificities of a concept, tree of its groups, map of the occurrences sorted by sort_uses; clusterings
  shown with their limits.
status: todo
priority: p2
created: &id001 2026-12-24
updated: *id001
entities:
- brick-frontend
- brick-call-tracing
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Asked by the user on 2026-12-24. Form proposed, not agreed:

- Specificities (lexical_field, concept): one bar per word, by z, with occurrences inside against expected; faded when the word is in fewer than 3 passages. The tool already returns these figures.
- Neighbours (lexical_field, term): ranked list by similarity; these are everyday language, not the author's use.
- Groups of lexical_field: tree of the average linkage with the cutting distance. The tool returns only the groups: the tree must be returned too. The threshold is not validated.
- sort_uses: map of the occurrences in two dimensions, coloured by group, a click opens the context; works and forms per group next to it. The coordinates are not returned today. A flat map distorts distances, and k-means cuts anything: always show the silhouette against its landmark, and say when there are no clear groups.

Data served by the retrieval service, with no LLM. Up to 25 s for 500 occurrences in sort_uses: keep the result rather than compute it at each display. See also task-retrieval-tool-docs-path-to-each-passage-and-seman, which asks for the diachronic chart.

2026-12-26: cooccurrence and sort_uses are shown in words and counts, without a chart (dec-the-path-of-a-term-reads-as-rows).
