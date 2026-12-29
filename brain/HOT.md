---
type: hot
updated: 2026-12-29
---

# Hot context
## Done
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Replay: exp-s7-eval-tool, 40 questions.
- Spikes done: S1, S4, S5, S7, S9 to S11. S6 closed without being run; S8 waits for q-hardware. S9 (exp-s9-graph-queries): no gain over search.
- Page of use merged (PR #116, 2026-12-29): `/suivi`, `GET /monitoring` (dec-page-of-use-reads-what-is-stored). Readers get it
  only from a new archive (textes-3, to build and publish with the user's yes); the README says nothing of it until then.

## In progress (branch docs/resolve-contradictions, PR #115, brought up to main on 2026-12-29)
- Audit of contradictions between memory, docs and code. Reference: hybrid_rerank nDCG@10 0.840, never set against S11 (0.752).
- User, 2026-12-28: v1 keeps its own engine in this repo, generation by each reader's Claude only; schema v2 validated. The engramm skill is no longer versioned (copy in ~/.claude/skills; scripts in use: brain/.hooks/).
- Installation merged (PR #114): `uv run outil.py installer | lancer | arreter`, archive textes-2 on trial. Left: a real inquiry (paid, ask first), readers.
- Trial copy kept, stopped: `~/essai-installation-bergson` (12 GB) and its containers essai-bergson-*; ask before deleting.

## Merged on 2026-12-26 and 27 (PR #108 to #113)
- Journal of the calls, tools around a word, trace format 3, sorting text of the chat; dissect v10 not kept, v8 in use.
- The user stops the changes to the questions: lim-some-questions-of-the-tree-follow-loosely, accepted.
- Ontology: only its list of relations serves, in the traces (dec-the-schema-serves-the-trace-only).
- The interface is built around the chat (dec-interface-around-the-chat); guide accepted as a first version.
  dec-assistant-ui-chat-shell, dec-one-thread-where-the-agent-sorts-each-message.

## Judgments (PR #86, merged in main on 2026-12-25)
- Phase 1 reached: every pooled passage judged, with its origin (dec-sampled-blind-review). Replay 20261214T152929Z:
  hybrid_rerank nDCG@10 0.840, MRR@10 0.940. The user's 20 targeted grades are in.

## The inquiry in the interface
- task-display-the-inquiry: the inquiry on a page of its own, from the C09 v7 trace (t-20261224-e67b047b), after the
  third mock-up (data/harness/C09-v6-maquette-3.html, untracked, drawn on the older trace t-20261224-ac11aa02).
  Built: read-only API routes, page /enquetes/:id (no link leads there), components in frontend/src/inquiry/ (dec-standalone-graph-component).

## Merged in main (PR #92 to #107; #93 closed, redone in #105)
- Ontology: schema v2 tested on passages 21-30, agreement 0.81 between two runs, 25 lines right of 29
  (dec-ontology-v2-terms-and-affinity). Never ask for another review sheet (dec-no-more-line-by-line-review-by-the-user).
- Query typology and tree building (dec-query-typology-graph, dec-tree-building-beta-then-planned); token vectors
  (dec-token-vectors-sort-the-uses-of-a-term); terms matched at query time (dec-term-inventory-matched-at-query-time).
- Four lexical tools served (dec-separate-harness-tools). lexical_field: grouping threshold not validated.
- Dissect v7 (now v8) and trace format 2 (now 3) (dec-trace-format). C09 run in full (1.36 $); the server now notes `repeated_words`.

## Next step
- Asked by the user on 2026-12-29: task-refactor-the-sidebar (lighter, near water green), then task-refactor-the-home-page (logo with a stylised low-resolution Bergson).
- Publication, with v8: the code, for each to install at home (dec-publish-the-code-for-each-to-install,
  task-make-the-tool-installable-by-someone-else).
- Asked: task-monitoring-page. Later: feat/lexical-charts, task-trace-metrics. To watch: what lexical_field brings is not established.
- Prototypes: eval/s9/links.py, eval/token_senses/run.py. Served: search,
  read_span, uses_by_work, cooccurrence, lexical_field, sort_uses, write_trace. API and MCP: two thin fronts over one retrieval service.

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection: always pass --ignore. One model-loading pytest at a time. One flaky frontend test, not identified (failed once in 11 runs on 2026-12-24).

## Open questions
- dec-opencode-providers to validate; q-judge-value-with-agent; q-mcp-apps-python-host; q-local-model-tool-loop.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends, dec-retrieval-first-eval, dec-ontology-v2-terms-and-affinity, dec-stable-passage-ids, dec-vector-roles, dec-query-time-reasoning-graph, dec-trace-format.
