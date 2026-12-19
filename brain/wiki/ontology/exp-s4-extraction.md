---
id: exp-s4-extraction
type: experiment
title: 'Spike S4: entity and relation extraction'
summary: Auto-acceptance rate and precision of extraction by the agent (and optionally a larger local model).
status: done
verdict: 'Precision 0.86 (25 of 29, Wilson 0.69 to 0.95), under the 0.90 target, which the sample cannot settle; agreement
  between two runs 0.81. No further extraction: relations are extracted at query time.'
decides:
- dec-the-ontology-holds-no-interpretation
- dec-ontology-v2-terms-and-affinity
- dec-extraction-only-at-query-time
created: &id001 2026-12-02
updated: 2026-12-18
verified: partial
verified_on: *id001
entities:
- brick-ontology-graph
- stack-claude-code
- concept-graduated-validation
sources:
- src-audit-03-refactoring-plan
- src-user-direction-2026-12-02
- src-user-direction-2026-12-04
- src-user-direction-on-precision-before-interpretation
- src-user-direction-on-ending-line-by-line-review
tests:
- dec-graduated-validation
- stack-claude-code
---

40 passages from 5+ works including the traps of audit 02 §7; the user reviews 100%. Success: valid JSON >= 98%, auto precision >= 0.90, auto rate >= 40%, correct polarity on ES p. 117.

Since 2026-12-03 also measures equivalences on explicit cues and attested apparente_a relations (dec-semantic-proximity-layer).

Since 2026-12-04 also estimates recall by multi-extractor capture-recapture, without human annotation (dec-extraction-recall-capture-recapture).

2026-12-14, setup: eval/s4/sample.py draws the 40 passages (seed 20261214, 5 per work, 400-1,600 characters, guide passages excluded except the ES p. 117 trap), works interleaved so any prefix spans several works. Each run writes eval/s4/run-<name>/evidence.jsonl and entities.yaml against knowledge/schema.yaml and the Bergson guide; eval/s4/review.py checks every line (relation, end types, verbatim quote, locuteur) and writes the review sheet. Labels outside the schema go to `other` with a label (MATTER step 2).

2026-12-14, run claude-1 (the connected agent, one pass, first 10 passages): 27 lines, all valid. Gaps it surfaced, for the user's review: no relation ties one of the author's own theses to its concept (proposed `porte_sur`, as LRMoo P129 is about); `illustre` cannot point to a Problème (thought experiments frame problems); practices such as yoga have no type; fictional and mythological names (Pierre and Paul, Dionysos) are not Personnes.

2026-12-14, user's answers on the gaps: `porte_sur` added to the schema (capital), `illustre` may target a Problème, practices left untyped, fictional names stay out. Run claude-1 relabelled (`relabelled_from` keeps the old `other` label) and completed with 6 `porte_sur` lines for theses it had already extracted (`added`): 33 lines, all valid.

2026-12-15, user's review of claude-1: 24 ok, 8 faux, 1 without verdict. Lines with a These or Argument: 10 ok, 7 faux; the others: 14 ok, 1 faux. Confidence did not separate them (faux up to 0.8, ok down to 0.3). Three thesis labels had been cut at a comma by unquoted YAML (8 lines affected, verdicts 14 and 15 void); fixed, and review.py now rejects such labels.

2026-12-15, new principle (dec-the-ontology-holds-no-interpretation), success criteria revised: precision >= 0.90, no automatic-rate threshold. Run claude-2 covers passages 1-20 under the new rules: 33 lines on passages 11-20 (eval/s4/review_claude-2_11-20.md, unseen passages, the real test) and 28 on 1-10 (one abstention). All valid. `confidence` left null; `prompt_hash` is the SHA-256 of schema plus guide, first 12 characters. No `critique` line yet.

2026-12-15, user's verdicts on lines 1-21 of claude-2 (passages 11-20): 20 ok, 1 faux (line 20, `porte_sur` for a concept only mentioned). The user's additions show omissions: passé, volonté, science, métaphysique, the phonograph discs. Lines 22-33 still to review.

2026-12-16, schema v2 (dec-ontology-v2-terms-and-affinity). The 53 verdicts are carried over to eval/s4/verdicts_v2.jsonl: 24 become 21 evidence lines (three pairs of poles merged), 17 `porte_sur` are kept as a sanity check for mention weights (only 2 negatives, too few to calibrate), 12 are archived with a reason (2 were void); 1 line added from the user's notes, the hesitant ones left out. Two lines to see again (`recheck`). review.py checks the v2 format; the v1 sheets stay as they are and lines 22-33 of claude-2 are not to be reviewed. Next extraction: passages 21-40 under v2, after the comparison of exp-s9-graph-queries.

2026-12-16, step 1 of the v2 test: two independent runs (claude-3a, claude-3b; same model and prompt eval/s4/extract_prompt.md, separate contexts) on passages 21-30. 29 and 25 lines, all valid; 22 common, agreement 0.81 (eval/s4/merge_runs.py); both abstain on the same two passages; 12 pairs of `affinite` found by both, none with a different mode. This measures repeatability, not precision: one model can repeat its own errors. The union, 32 lines, awaits the user's verdicts in eval/s4/review_claude-3_21-30.md (the sheet does not say which lines are common). Open points of the schema: definition against property; `locuteur` of an `attribue` line; simple mentions that repeat an entity already in another line.

2026-12-16, user's verdicts on claude-3 (eval/s4/score.py): 25 right of 29 judged, 0.86 (Wilson 0.69 to 0.95), three lines without verdict. Below the 0.90 target, which the sample is too small to confirm or reject. Found by both runs: 18 of 20; by one: 7 of 9. `affinite` 15 of 17, definitions 6 of 7. The four lines not accepted: two rest on « conception nouvelle », with no referent; one on a term too vague (« ébranlements »); one on an occasional phrase. The added omissions are mostly images in passing (route, traction, empiétement, noyés, pendus), so `illustre` had poor recall. Schema and guide corrected; passages 21-30 are now in the guide and can no longer serve as an unseen test. These are the last verdicts by the user (dec-no-more-line-by-line-review-by-the-user).

2026-12-16: the Wilson interval above takes the lines as independent. A bootstrap over the 7 passages with judged lines gives 0.67 to 0.97 (over lines: 0.72 to 0.97).

The repository is public and q-corpus-license is open: the review sheets and extraction inputs hold whole passages, so they are ignored by git and stay on the user's machine. The verdicts and notes on claude-3 are versioned in eval/s4/verdicts_claude-3.jsonl, the earlier ones in verdicts_v2.jsonl. Same rule for the outputs of S9: ids and short quotes only.

2026-12-18: closed. The user gives no more verdicts (dec-no-more-line-by-line-review-by-the-user) and the corpus is no longer extracted as a whole (dec-extraction-only-at-query-time), so passages 31-40 are not run.
