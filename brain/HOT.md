---
type: hot
updated: 2026-12-24
---

# Hot context

## Done
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Replay: exp-s7-eval-tool, 40 questions.
- Spikes done: S1, S4, S5, S7, S9, S10, S11 (dissect v3, nDCG@10 0.867). S6 not run; S8 waits for q-hardware.
- S9 (exp-s9-graph-queries): no gain over search; dec-cooccurrence-candidate-tool, dec-query-time-reasoning-graph.

## In progress (branch feat/display-inquiry, from main)
- task-display-the-inquiry: the inquiry on a page of its own, from the C09 v7 trace (t-20261224-e67b047b), after the
  third mock-up (data/harness/C09-v6-maquette-3.html, untracked, drawn on the older trace t-20261224-ac11aa02).
  Built: four read-only API routes, page /enquetes, components in frontend/src/inquiry/ (dec-standalone-graph-component).
  421 Python and 163 frontend tests pass; the 15 local traces open.
- After the user's first look: functions good, look redone (frontend-design skill, one hue per voice), terms clickable
  everywhere, `repeated_terms` noted by the server (dec-trace-format), analyses computed on request (/lexicon).
- Frontend notes of 2026-12-08 taken up in brain/ (src-user-direction-on-the-frontend), without what is out of date.
- assistant-ui 0.16.0 tried with these components in a static thread: works; streaming not tried.

## Merged in main (PR #92 to #103, all but #93)
- Ontology: schema v2 tested on passages 21-30, agreement 0.81 between two runs, 25 lines right of 29
  (dec-ontology-v2-terms-and-affinity). Never ask for another review sheet (dec-no-more-line-by-line-review-by-the-user).
- Query typology and tree building (dec-query-typology-graph, dec-tree-building-beta-then-planned); token vectors
  (dec-token-vectors-sort-the-uses-of-a-term); terms matched at query time (dec-term-inventory-matched-at-query-time).
- Four lexical tools served (dec-separate-harness-tools). lexical_field: grouping threshold not validated.
- Dissect v7 and trace format 2 (dec-trace-format). C09 run in full (1.36 $): all recorded but the links, which the
  agent did not declare; since then the server notes words said again (`repeated_words`, absent from that trace).

## Other branches
- PR #93 (feat/per-corpus-mcp-texts, MCP texts from the corpus configuration): still open, not in main. Its base branch
  docs/roadmap-at-t0 is merged.
- PR #86 (pooled judgments, draft, worktree bergson-rag-wt-pooled): optional grades, task-judge-the-unjudged-
  pooled-passages. Rebase on main, then run scripts/migrate_ids.py on its judgment files. User grading
  eval/judgments_blind2.md (untracked copy in the main worktree; grades go back to PR #86).
- docs/frontend-assistant-ui (legacy ids, conflicts): not to be merged; its frontend notes were taken up by hand.

## Next step
- New look: "excellent starting point" (user). Left on C09: the unaided reading (criterion in task-display-the-inquiry).
- Frontend: one short branch per subject, each from main: feat/assistant-ui-chat first (streaming trial, then
  dec-assistant-ui-chat-shell, still proposed), feat/lexical-charts, style/app-screens. Also task-trace-metrics.
- To watch: v7 declares no lead yet; v5 cites fewer works than v4; what lexical_field brings is not established.
- Prototypes: eval/s9/links.py, eval/token_senses/run.py. Served: search,
  read_span, uses_by_work, cooccurrence, lexical_field, sort_uses, write_trace. API and MCP: two thin fronts over one retrieval service.
- Agreed on 2026-12-16, not coded: attested = explicit cue and two agreeing runs; salient nouns become Termes
  (G2 >= 50, ratio >= 3). Never commit whole passages (q-corpus-license).

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection: always pass --ignore. One model-loading pytest at a time. One flaky frontend test, not identified (failed once in 11 runs on 2026-12-24).

## Open questions
- dec-opencode-providers to validate; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-corpus-license; q-mcp-apps-python-host; q-local-model-tool-loop; q-lexical-resource-license.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends, dec-retrieval-first-eval, dec-ontology-v2-terms-and-affinity, dec-stable-passage-ids, dec-vector-roles, dec-query-time-reasoning-graph, dec-trace-format.
