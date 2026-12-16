---
id: exp-s9-graph-queries
type: experiment
title: 'Spike S9: structured graph queries by the agent'
summary: On research subjects, does an agent writing graph queries bring better passages and links than
  search alone?
status: planned
tests:
- stack-ladybugdb
- brick-graph-channel
created: &id001 2026-12-08
updated: 2026-12-16
verified: unchecked
entities:
- brick-graph-channel
- brick-ontology-graph
- stack-ladybugdb
- stack-claude-code
- concept-ppr
sources:
- src-user-direction-on-graph-queries
- src-spike-s1-measurements
- src-user-direction-on-ending-line-by-line-review
---

## Question

Two uses of the graph complement each other. Association (PPR in memory with scipy, exp-s6-ppr) ranks what surrounds a few passages. Structured queries (a pattern of relations, works and counts) return the cases that meet exact conditions. Can the agent write the second kind from a research subject, and does it help?

## Protocol

Revised on 2026-12-16, to run before any larger extraction: 8 to 10 complex questions, the three subjects below included (only 5 of the 40 evaluation questions span several works). Three conditions: search alone; search plus a graph without an LLM (co-occurrence of two terms plus contrast cues); search plus the v2 graph, extracted only on the passages these questions need. If the v2 graph does not beat the second, the second is kept. Example of what it must improve on: intuition and intelligence occur together in 47 passages of 5 works, 28 of them with a contrast cue.

Proposed on 2026-12-16, not yet agreed: ten questions drafted in eval/s9/questions_draft.md (three subjects below, doctoral theses on Bergson), each with expected axes written by the user before any result. Steps: (1) reliability of the schema, two independent extractions of S4 passages 21-30, agreement per relation and mode, then the user's verdicts; (2) pilot on three questions; (3) the rest. Passages to extract: the pool brought by search and by co-occurrence, so the test measures splitting and grouping, not the discovery of passages. Judged blind, see below.

2026-12-16, the user corrected the questions (ten kept, C08 shortened; frozen without the axes in eval/s9/questions.yaml, the only file the tested agents read). The expected axes are an indication for comparison, not a gold standard, and four questions have none (C06, C08, C09, C10): the user finds their own knowledge of them too limited. So coverage of the axes is no criterion. Proposed instead: (a) checked against the passages, does each passage do what its group claims (opposes, likens, reports); (b) the user's blind preference between the three conditions, on the splitting and on the groups; (c) the axes, where given, read only after the judgement. The user also expects common patterns across works (C02, C09, C10).

Limits to watch: the graph can gather the images of C03 but not analyse their style (dec-form-analysis-out-of-scope); a mechanism such as the retrospective illusion (C02) is a node only if the corpus defines or relates the words that name it.

Original protocol, its order replaced by the above: after S4 and the schema validation. Same agent, same subjects, with search alone, then with the graph; the user judges blind which passages and links are better. Candidate tool: LadybugDB, read-only, rebuilt from `knowledge/`, next to Qdrant, with a time limit per query. Success threshold to set with the user before the run.

- « Possibilité et virtualité chez Bergson »: distinctions and their change across works; "possible" also has an everyday sense.
- « À la traque des chimères métaphysiques »: the word is rare (6 passages), so the subject must be restated in Bergson's terms; linked problems, critiques and doctrines.
- « Prose fluide pour une pensée mouvante »: what Bergson says of language and images, set against how he writes; needs close reading on top of every channel, without measuring form (dec-form-analysis-out-of-scope).

Watch for queries that are valid but miss the meaning, and for conclusions drawn from an absent relation: extraction is never complete.

Speed on a synthetic ontology of 5,000 concepts and 100,000 relations, run on 2026-12-08, script not kept: 1 ms (median) for one relation counted over works, 0.3 s and up to 5 s for a three-step pattern.

## Result

Planned.

## Judging, revised on 2026-12-16

The user agreed to judge the exactness of the groups, but cannot grade 3 conditions on 10 questions. Proposed, not yet agreed: an agent that does not know the condition checks every group against its passages, on all questions; the user compares only co-occurrence and v2 graph, blind, on the three pilot questions (C01, C02, C10), one short page each. Three comparisons are an opinion, not a measure, and the checking agent may share the errors of the tested one. The axes are read afterwards, by idea and not by wording (C02: the retrospective illusion under any name). For C03 the agent sorts and analyses the images the graph gathers; the dissect skill now says so, in the same version for all conditions.

## Pilot runbook (2026-12-16, nothing run yet)

Agreed by the user: pilot on C01, C02, C10 with sub-agents; their part is three blind comparisons of one page. The details below are a plan, to adjust if needed. Launch when the user says so.

1. Pool: for each question, passages from `search` (the question and its sub-questions, dissect skill) and from co-occurrence of its main words. Cap near 40 passages per question; say what was cut.
2. Extraction: two sub-agents with separate contexts, from eval/s4/extract_prompt.md adapted to the new input file and ids (it names passages 21-30). Inputs give each passage with its two neighbours. Check with eval/s4/review.py (`--check-only`; it reads its passages from eval/s4/passages.yaml, so it needs the pool's list), merge with eval/s4/merge_runs.py. Found by both with a cue: attested; otherwise suggested. No review sheet.
3. Graph of condition 3: a script groups ends by lemma, adds the salient nouns (dec-ontology-v2-terms-and-affinity, formula and thresholds) and the computed mentions, and answers simple queries: a term's links by mode and work, with quote, locuteur and status. No PPR, no LadybugDB in the pilot.
4. Condition 2: same form of answers from the sentences holding both words and a contrast cue. Cues tried on intuition and intelligence: tandis que, au contraire, différence, différent, distinguer, distinct, opposer, inverse, contraire; add d'une part / d'autre part, which was missed. It must get a fair chance: do not tune only condition 3.
5. Answers: one sub-agent per question and condition (nine), same skill version and same search budget, reading eval/s9/questions.yaml and never questions_draft.md nor brain/. Output of one page: the split into sub-questions, then groups of passages, each with its claim (opposes, likens, reports) and quotes.
6. Check: a sub-agent that does not know the condition tests every claim of every group against its passage.
7. User: conditions 2 and 3 for each question, blind, order drawn at random, key kept in a separate file. Then the axes of questions_draft.md, by idea and not by wording.

Outputs under eval/s9/. The pool comes from search and co-occurrence, so the pilot tests splitting and grouping, not the discovery of passages.
