---
type: hot
updated: 2026-12-26
---

# Hot context

## Done
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Replay: exp-s7-eval-tool, 40 questions.
- Spikes done: S1, S4, S5, S7, S9 to S11. S6 not run; S8 waits for q-hardware.
- S9 (exp-s9-graph-queries): no gain over search; dec-cooccurrence-candidate-tool, dec-query-time-reasoning-graph.

## In progress (branch feat/guide-and-sources, from main)
- The interface around the chat (dec-interface-around-the-chat), plan and mock-up approved by the user: search without an agent,
  list of inquiries, settings and old guide removed; `/guide` and `/guide/sources` new; uses by work sorted by number or rate.
- Order agreed with the user: (1) repairs of the thread and (2) other screens, done;
  (3) next: task-explain-the-tools-and-the-path-of-a-term, mock-up first, texts ready in frontend/src/inquiry/tools.ts;
  (4) skill: task-keep-off-topic-answers-short, task-make-the-questions-of-the-tree-follow-from-one-ano, text shown first.
  Then step 5 (follow-ups, versions). The merge is decided with the user.
- Chat merged (PR #106): dec-assistant-ui-chat-shell, dec-one-thread-where-the-agent-sorts-each-message; a shown trace never changes.

## Judgments (PR #86, merged in main on 2026-12-25)
- Phase 1 reached: every pooled passage judged, with its origin (dec-sampled-blind-review). Replay 20261214T152929Z:
  hybrid_rerank nDCG@10 0.840, MRR@10 0.940. The user's 20 targeted grades are in.

## The inquiry in the interface
- task-display-the-inquiry: the inquiry on a page of its own, from the C09 v7 trace (t-20261224-e67b047b), after the
  third mock-up (data/harness/C09-v6-maquette-3.html, untracked, drawn on the older trace t-20261224-ac11aa02).
  Built: read-only API routes, page /enquetes/:id (no link leads there), components in frontend/src/inquiry/ (dec-standalone-graph-component).

## Merged in main (PR #92 to #106; #93 closed, redone in #105)
- Ontology: schema v2 tested on passages 21-30, agreement 0.81 between two runs, 25 lines right of 29
  (dec-ontology-v2-terms-and-affinity). Never ask for another review sheet (dec-no-more-line-by-line-review-by-the-user).
- Query typology and tree building (dec-query-typology-graph, dec-tree-building-beta-then-planned); token vectors
  (dec-token-vectors-sort-the-uses-of-a-term); terms matched at query time (dec-term-inventory-matched-at-query-time).
- Four lexical tools served (dec-separate-harness-tools). lexical_field: grouping threshold not validated.
- Dissect v7 and trace format 2 (dec-trace-format). C09 run in full (1.36 $): all recorded but the links, which the
  agent did not declare; since then the server notes words said again (`repeated_words`, absent from that trace).
- docs/frontend-assistant-ui (legacy ids, conflicts): not to be merged; its frontend notes were taken up by hand.

## Next step
- Left on C09: the unaided reading, at /enquetes/t-20261224-e67b047b, before the guide is read (criterion in task-display-the-inquiry).
- Later: feat/lexical-charts, task-trace-metrics.
- To watch: v7 declares no lead yet; v5 cites fewer works than v4; what lexical_field brings is not established.
- Prototypes: eval/s9/links.py, eval/token_senses/run.py. Served: search,
  read_span, uses_by_work, cooccurrence, lexical_field, sort_uses, write_trace. API and MCP: two thin fronts over one retrieval service.
- Agreed on 2026-12-16, not coded: attested = explicit cue and two agreeing runs; salient nouns become Termes
  (G2 >= 50, ratio >= 3). Whole passages may be committed (dec-corpus-in-the-public-domain).

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection: always pass --ignore. One model-loading pytest at a time. One flaky frontend test, not identified (failed once in 11 runs on 2026-12-24).

## Open questions
- dec-opencode-providers to validate; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-mcp-apps-python-host; q-local-model-tool-loop; q-lexical-resource-license.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends, dec-retrieval-first-eval, dec-ontology-v2-terms-and-affinity, dec-stable-passage-ids, dec-vector-roles, dec-query-time-reasoning-graph, dec-trace-format.
