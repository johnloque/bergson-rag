---
type: hot
updated: 2026-12-09
---

# Hot context

## Done 2026-12-02/08
- Corpus pinned at bergson-synoptique 039143d (2,164 chunks); generation via OpenCode or Claude Code
  (dec-two-generation-backends). Replay: `uv run --group eval python -m eval.scripts.run_replay`
  (exp-s7-eval-tool), 40 questions in eval/questions.yaml (rule-read-replay-statistics).
- S5 passed (exp-s5-mcp, dec-whole-passages); S8 waits for hardware (q-hardware). S1: Qdrant stays
  (dec-store-interface). Graph: dec-ppr-propagation, dec-ppr-modes, dec-vector-roles.

## Done 2026-12-09
- S10 (PR #88): `uv run --group eval python -m eval.scripts.lexical_kinship build`, then `report`;
  fastText extract in data/processed/fasttext/ (98 MB), source in models_cache/fasttext/.
- S10 done (s10_lexical_kinship_20261209T164452Z.md): criterion met by the user's judgement; fields of
  20 neighbours pruned by the agent; light field over-represented around no concept; groups separate words.
- Decided with the user: terms enter by their ColBERT vector in the question, never by comparing the
  sentence vector with occurrence vectors (dec-ppr-propagation, dec-vector-roles revised).
- Decided: field weight = similarity to the seed word x idf, passages ranked by BM25 over the field
  (dec-weight-of-a-lexical-field-in-a-passage).
- Over-representation test written for the user, who wants it explained again regularly:
  rule-how-to-read-the-field-over-representation-test. Explain from that note when asked.
- Decided: a query word absent from the corpus enters by its fastText neighbours, low weight, filtered by the agent.

## Done 2026-12-09, S11 preparation
- Draft of .claude/skills/dissect/SKILL.md (uncommitted, not yet run): calls only the tools present,
  reading rules from the history of philosophy (who speaks, order of reasons, diachronic reading,
  implicit interlocutors as context only, no anachronism). See dec-dissect-skill.
- Draft approved; bias declared in exp-s11-agent-query-strategy. Tool docs to come: path to each
  passage, affinity charts (task-retrieval-tool-docs-path-to-each-passage-and-seman).

## Other branches
- docs/frontend-assistant-ui (committed, not pushed): frontend decisions, all proposed, on top of
  feat/pooled-judgments (PR #86, draft). Rebase it once #86 is merged.
- Pooled judgments (on #86): waiting for the user's 40 blind grades (eval/judgments_blind1.md).

## Next step
- Run S11 next session (threshold agreed: D +2 items recall@10 over A, at most 1 lost elsewhere).
- S10 in PR #88. S11 planned (exp-s11-agent-query-strategy) on exp/s11-agent-query-strategy, stacked on it.
- Design choices fixed until further notice; grouping to become an agent tool
  (task-expose-the-grouping-of-words-around-a-concept-as-a).
- Then the Problem-type schema before S4 (task-propose-the-ontology-schema-with-a-problem-type); S9 after S4.

## To check
- exp-s3-dense: success criterion already met (dense finds 10 of 12); raise it before running the spike.
- Search p95 with reranker is 4.1 s on 40 questions; phase 3 targets 1.5 s.
- tests/test_indexing.py writes to the real Qdrant collection; a separate test collection would be safer.
- One unidentified flaky frontend test (1 failure in 10 runs).

## Open questions to settle first
- Validate dec-opencode-providers; q-claude-code-local-invocation; q-judge-value-with-agent;
  q-ontology-schema-validation; q-review-budget; q-corpus-license; q-local-model-tool-loop;
  q-lexical-resource-license.

## Read first
- PROJECT.md, ROADMAP.md, dec-llm-free-retrieval-service, dec-two-generation-backends,
  dec-retrieval-first-eval, dec-vector-roles, dec-ppr-propagation, lim-sequential-ids.
