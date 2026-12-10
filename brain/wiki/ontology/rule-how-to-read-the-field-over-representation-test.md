---
id: rule-how-to-read-the-field-over-representation-test
type: rule
title: How to read the field over-representation test
summary: A field is over-represented around a concept if its weighted rate is higher in passages with
  the concept, by a permutation test on passages.
status: active
created: &id001 2026-12-09
updated: *id001
verified: unchecked
entities:
- stack-fasttext
- brick-ontology-graph
sources:
- src-user-direction-on-entry-points-and-field-weighting
severity: recommended
verification: A claim that a field goes with a concept quotes the ratio, its interval and the corrected p-value.
applies_to:
- brick-ontology-graph
derives_from:
- dec-weight-of-a-lexical-field-in-a-passage
- src-user-direction-on-entry-points-and-field-weighting
---

## Statement

Question: is field F (say, light) more present where Bergson writes concept C?

1. **Groups.** Only the works where C occurs. Group A: passages with C. Group B: the other passages of the same works. Keeping to the same works stops a whole work on physics from faking a link.
2. **Measure.** In each group, the weighted rate of F (dec-weight-of-a-lexical-field-in-a-passage), C itself not counted. Dividing by the number of words removes the length effect: passages with a concept are longer and would otherwise hold more of everything.
3. **Effect, standardized by work.** The weight of F actually found in A, divided by the weight expected if each passage of A had the rate of the passages of its own work without C. 1.3 means F is 30% more present around C than elsewhere in the same works. Without this, a concept concentrated in one work (souvenir in Matière et mémoire) would inherit that work's vocabulary: the plain ratio A / B mixed the two effects (corrected 2026-12-09, after a first run where permutation and interval disagreed).
4. **p-value (permutation).** Inside each work, the labels "with C" and "without C" are shuffled among passages, keeping group sizes, and the ratio recomputed, 10,000 times with a fixed seed. p is the share of shuffles reaching the observed ratio (one-sided: the question is "more present"). The unit is the passage, not the word: words of a field come in clusters, so a test that counts words as independent draws overstates significance.
5. **Interval.** 95% bootstrap interval of the ratio: passages redrawn with replacement inside each work and group. It says how far the ratio could move with other passages of the same kind.
6. **Several concepts.** When 20 concepts are tested, about one would pass by chance at 5%: p-values are corrected by Benjamini-Hochberg, and only corrected ones are quoted.

## Rationale

Read the ratio and its interval first, the p-value second. A p above 0.05 does not show that F and C are unrelated. A significant ratio says that F and C go together in the text, not why: an image, a technical passage or a shared topic can all produce it. The list of words over-represented around a concept is a ranking to propose words, not this test.
