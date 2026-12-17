---
id: exp-token-vectors-senses-of-a-word
type: experiment
title: 'Test: BGE-M3 token vectors sort the occurrences of a word by sense'
summary: 'Computed on demand for one word (possible) in MM, EC and PM: do the groups of occurrences match
  senses the user recognises?'
status: done
created: &id001 2026-12-17
updated: *id001
verified: unchecked
entities:
- stack-bge-m3
- brick-ontology-graph
sources:
- src-user-direction-on-the-roadmap-after-s9
tests:
- stack-bge-m3
decides:
- dec-token-vectors-sort-the-uses-of-a-term
verdict: 'Success at the threshold (user, 2026-12-17): groups possible as concept (6-7/8) and everyday fixed phrases (5-6/8); determiner agreement 281/313, a weak control.'
---

## Question

In the agent harness (dec-query-time-reasoning-graph), BGE-M3 token vectors keep one use: sorting the occurrences of a word by sense, and following a sense across works. exp-bge-m3-token-vectors-probe only separated Bergson's use from invented everyday sentences, on two words of one work. Do they separate senses inside the corpus?

## Protocol

Approved by the user on 2026-12-17, details to agree before the run. One word, possible, in Matière et mémoire, L'Évolution créatrice and La Pensée et le mouvant. Vectors computed on demand for its occurrences only, no index; time measured. Occurrences grouped without labels; each group shown with a few short contexts and its spread across works. The user judges in a few minutes whether the groups hold (for instance the everyday possible against the possible as concept, the mirage of the present in the past).

Fixed on 2026-12-17, before the run (script eval/token_senses/run.py):

- Occurrences: the forms possible and possibles in the passages of 1896_MM, 1907_EC and 1934_PM (313).
- Context fed to the model: 60 words on each side, inside the passage. Vector: ColBERT head of BGE-M3 at the pinned revision (wider than the hidden state in exp-bge-m3-token-vectors-probe), mean over the word's sub-tokens, normalized.
- Groups: k-means, k from 2 to 6 chosen by silhouette, seed 0. Each group shows its size, its spread over the three works, the 5 contexts closest to its centre and 3 drawn at random, 12 words on each side.
- Control: a rule that calls a use nominal when a determiner precedes (le, du, au, un, des, les, ce, aux possible). If the groups only redo this rule, vectors add nothing.

Success: the user names at least two groups as different senses; in each named group at least 6 of the 8 contexts fit the name; the groups agree with the determiner rule on less than 90 % of occurrences. Otherwise the tool is dropped and no occurrence collection is built.

## Result

Run on 2026-12-17, reproduced identically on a second run; 5 s to load the model, 15 s for the 313 vectors. Silhouette weak (0.103 at k = 2, lower above): 2 groups kept.

- Group A (206; MM 52, EC 79, PM 75): named by the user "possible raised to a concept" (action possible, expérience possible, le possible against the real); 6 to 7 of 8 contexts fit.
- Group B (107; MM 30, EC 44, PM 33): named "everyday possible, fixed phrases" (autant que possible, le plus grand nombre possible, le meilleur parti possible); 5 of 8 fit, 6 with one the user hesitated on.
- Agreement with the determiner rule: 281/313 = 89.78 %. Weak control: both groups are mostly adjectival, so the score equals the share of adjectival uses and a single group would reach it too. A still holds 29 of the 32 uses after a determiner.

Verdict, the user's on 2026-12-17: success, at the threshold on two criteria. The split goes beyond nominalisation and is the more useful one. The tool is kept for the agent: it sorts the uses of a given term in context. Tested on one word only.
