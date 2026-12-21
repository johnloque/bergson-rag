---
type: hot
updated: 2026-12-21
---

# Hot context

## Done
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Replay: exp-s7-eval-tool, 40 questions.
- Spikes done: S1, S4, S5, S7, S9, S10, S11 (dissect v3, nDCG@10 0.867). S6 not run; S8 waits for q-hardware.
- S9 (exp-s9-graph-queries): no gain over search; dec-cooccurrence-candidate-tool, dec-query-time-reasoning-graph.

## In progress (branch feat/harness-tools, from feat/dissect-v4)
- task-serve-the-harness-tools-over-mcp closed (dec-separate-harness-tools): the four tools are served
  (src/lexicon/, scripts/build_lexicon.py, scripts/build_vectors.py).
- sort_uses agreed by the user (src/lexicon/groups.py); correction by form is an option, suggested when groups follow it.
- lexical_field: vectors in data/processed/fasttext/ (vectors.npy, words.json; `make build-vectors`); the old
  kinship.npz is no longer read. Grouping threshold not validated. Order for type 4: dec-query-typology-graph.
- Dissect v4 written, task closed; v3 frozen in eval/harness/dissect_v3.md. C01 reruns: exp-c01-rerun-with-the-harness-tools.
- Comparison with dissect v3 done (exp-harness-against-dissect-v3): undecided, v4 kept for its trace
  (dec-keep-dissect-v4-for-its-trace). Checks held, traces closed; lexical_field still never called.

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
- Improve dissect v4, content to agree with the user first: task-make-the-final-answer-of-dissect-v4-clearer and
  task-try-lexical-field-and-sort-uses-on-a-question-that (more philosophical, lexical_field used). Test on new questions,
  not C01, C03, C04, C08. Runner: eval/scripts/run_harness.py; server: `make mcp`, `make mcp-stop` (6.3 GB).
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
