---
type: hot
updated: 2026-12-24
---

# Hot context

## Done
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Replay: exp-s7-eval-tool, 40 questions.
- Spikes done: S1, S4, S5, S7, S9, S10, S11 (dissect v3, nDCG@10 0.867). S6 not run; S8 waits for q-hardware.
- S9 (exp-s9-graph-queries): no gain over search; dec-cooccurrence-candidate-tool, dec-query-time-reasoning-graph.

## In progress (branch feat/harness-tools, from feat/dissect-v4)
- The four harness tools are served (dec-separate-harness-tools; src/lexicon/, scripts/build_lexicon.py, build_vectors.py).
- lexical_field: vectors in data/processed/fasttext/ (vectors.npy, words.json; `make build-vectors`). Grouping threshold not validated. Order for type 4: dec-query-typology-graph.
- Dissect v3 and v4 frozen in eval/harness/. v4 against v3: undecided, v4 kept for its trace (exp-harness-against-dissect-v3).
- Dissect v5 (commit 9499929): problem first, `expects` and `astonishment` in the trace, two jobs for lexical_field, answer
  carried by a thesis. Adopted after its blind test on C07 and C05 (exp-dissect-v5-against-v4).

## Phase 7 branches (pushed, no PR yet): feat/agent-harness, feat/query-typology, exp/token-vectors-possible
- dec-query-typology-graph (ten S9 trees judged very relevant), dec-tree-building-beta-then-planned,
  dec-term-inventory-matched-at-query-time, dec-token-vectors-sort-the-uses-of-a-term.

## Branch docs/roadmap-agent-harness (pushed, no PR yet): roadmap after S9, GLiNER dropped
- dec-extraction-only-at-query-time, dec-hybrid-search-atomic-tool, dec-api-and-mcp-fronts.

## Branch feat/s4-extraction (pushed, no PR yet, from feat/ontology-definitions)
- exp-s4-extraction: dec-the-ontology-holds-no-interpretation (no arguments, no theses, abstain when in doubt).
- Schema v2 (dec-ontology-v2-terms-and-affinity) tested on passages 21-30: agreement 0.81 between two runs, 25 lines
  right of 29 (0.86). Rules corrected since: short ends, no unidentified referent, one line per image.
- Never ask for another review sheet (dec-no-more-line-by-line-review-by-the-user). User grading eval/judgments_blind2.md (untracked copy in the main worktree; grades go back to PR #86).

## Other branches
- PR #86 (pooled judgments, draft, worktree bergson-rag-wt-pooled): optional grades, task-judge-the-unjudged-
  pooled-passages. Rebase on main, then run scripts/migrate_ids.py on its judgment files.
- docs/frontend-assistant-ui uses legacy ids: same migration after rebase. Old worktrees no longer match Qdrant.

## Next step
- Reports of astonishment settled on C09 (two questions opened, judged legitimate by the user). No unused question is left.
- Third mock-up on C09 written (data/harness/C09-v6-maquette-3.html, untracked), to be reviewed (task-display-the-inquiry). Then: task-record-the-whole-inquiry-in-the-trace; task-trace-metrics after.
  Runner: eval/scripts/run_harness.py; `make mcp`, `make mcp-stop` (6.3 GB).
- Dissect v6 = v5 reworded after the API refusals (dec-reports-on-the-texts-not-on-the-agent); v5 frozen in eval/harness/.
  One whole session on Opus 5.6; on 5.5 only the first call was probed.
- To watch: v5 cites fewer works than v4 (4 against 5 or 6); what lexical_field brings is not established.
- Prototypes: eval/s9/links.py, eval/token_senses/run.py. Served: search,
  read_span, uses_by_work, cooccurrence, lexical_field, sort_uses, write_trace. API and MCP: two thin fronts over one retrieval service.
- Agreed on 2026-12-16, not coded: attested = explicit cue and two agreeing runs; salient nouns become Termes
  (G2 >= 50, ratio >= 3). Never commit whole passages (q-corpus-license).

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection: always pass --ignore. One model-loading pytest at a time. One flaky frontend test.

## Open questions
- dec-opencode-providers to validate; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-corpus-license; q-local-model-tool-loop; q-lexical-resource-license.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends, dec-retrieval-first-eval, dec-ontology-v2-terms-and-affinity, dec-stable-passage-ids, dec-vector-roles, dec-query-time-reasoning-graph, dec-trace-format.
