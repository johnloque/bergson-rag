---
type: hot
updated: 2026-12-17
---

# Hot context

## Done
- Phase 2 reached (dec-stable-passage-ids): passage ids bergson_1907_EC_s3_p15, two ingestions identical.
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks). Replay: `uv run --group eval python -m
  eval.scripts.run_replay` (exp-s7-eval-tool), 40 questions (rule-read-replay-statistics).
- Spikes done: S1 (Qdrant stays), S5, S7, S9, S10, S11 (dissect v3, nDCG@10 0.867 vs 0.752). S6 not run. S8 waits
  for q-hardware.
- S9 (exp-s9-graph-queries): neither the v2 graph nor co-occurrence beat search alone. Decided 2026-12-17:
  dec-cooccurrence-candidate-tool (no larger extraction) and dec-query-time-reasoning-graph (graph built for each
  question as the trace of the agent's reasoning, question tree, no PPR; aim: a doctoral student's preliminary work).

## In progress (branch feat/s4-extraction, from feat/ontology-definitions)
- exp-s4-extraction: claude-1 reviewed (24 ok, 8 faux, mostly theses and arguments). New principle,
  dec-the-ontology-holds-no-interpretation: no arguments, no theses of the author, abstain when in doubt.
- Run claude-2: 20 ok, 1 faux on the 21 lines reviewed. The rest of its sheets is not to be reviewed (schema v1).
- Schema v2 (dec-ontology-v2-terms-and-affinity) tested on passages 21-30: agreement 0.81 between two runs, 25 lines
  right of 29 (0.86). Rules corrected since: short ends, no unidentified referent, one line per image.
- The user reviews no more lines (dec-no-more-line-by-line-review-by-the-user): never ask for another sheet.
- User grading eval/judgments_blind2.md (untracked copy in the main worktree; grades go back to PR #86).

## Other branches
- PR #86 (pooled judgments, draft, worktree bergson-rag-wt-pooled): eval/judgments_blind2.md (20 passages,
  rerank vs hybrid) waits for the user's grades; optional, see task-judge-the-unjudged-pooled-passages. Rebase on
  main, then run scripts/migrate_ids.py on its judgment files.
- docs/frontend-assistant-ui uses legacy ids: same migration after rebase. Old worktrees (bergson-rag-s11,
  bergson-rag-wt-s1-store) no longer match the shared Qdrant index.

## Next step
- Phase 7 is now ms-phase7-agent-harness: draw up with the user a typology of queries (draft of seven types given on
  2026-12-17: locate, define, evolution across works, relate two notions, reconstruct a problem, confront another
  author, transpose) and map tools to types; then a stopping rule, a step that looks for what contradicts, and a
  success criterion (judge the trace, not only the page).
- Tools for the agent: search, read_span, lookup_terms, fastText kinship, lexical fields both ways (from an image,
  from a concept: S10), co-occurrence with specificity (eval/s9/links.py), BGE-M3 token vectors. Only search and
  read_span are served.
- Agreed on 2026-12-16, not coded: attested = explicit cue and two agreeing runs; salient nouns become Termes
  (G2 >= 50, ratio >= 3); lookup_terms for corpus words that are no Terme.
- Public repository: never commit whole passages (q-corpus-license); S9 outputs keep ids and short quotes.

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection; a separate test collection would be safer.
- One unidentified flaky frontend test (1 failure in 10 runs).

## Open questions
- dec-opencode-providers to validate; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-corpus-license; q-local-model-tool-loop;
  q-lexical-resource-license.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends,
  dec-retrieval-first-eval, dec-ontology-v2-terms-and-affinity, dec-stable-passage-ids, dec-vector-roles, dec-query-time-reasoning-graph.
