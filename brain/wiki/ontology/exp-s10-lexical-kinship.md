---
id: exp-s10-lexical-kinship
type: experiment
title: 'Spike S10: kinship between words with fastText'
summary: Do the fastText neighbours of a lemma give usable semantic fields, from an image and from a concept?
status: done
created: &id001 2026-12-08
updated: 2026-12-09
verified: checked
verified_on: 2026-12-09
entities:
- stack-fasttext
- brick-ontology-graph
sources:
- src-user-direction-on-lexical-kinship
- src-grave2018fasttext
tests:
- stack-fasttext
- dec-semantic-proximity-layer
verdict: 'Met. User judged image lists 15 and 16 of 20 relevant, concept lists 19 of 20 (virtuel) and very relevant (possible); light field over-represented around no concept once weighted and standardized by work. Fields of 20 neighbours, pruned by the agent.'
decides:
- dec-weight-of-a-lexical-field-in-a-passage
---

## Question

A field is the neighbourhood of a word, computed on demand, not an object to build. Is that enough to work at corpus scale?

## Protocol

One fastText vector per noun, verb and adjective of the corpus, kept in a small file outside git; counts come from the existing lemma files. Two uses, shown to the user on "possible" and "virtuel":

- from an image: neighbours of one or several words, then the passages and concepts where they occur, per work;
- from a concept: words over-represented around it, compared with passages of the same work without it, then ordered by kinship.

Control for passage length: in a first try the light field looked over-represented around every concept tested.

Success, agreed 2026-12-09: for each word and each use, at least 12 of the first 20 items judged relevant by the user; per word, the light field no longer over-represented around every concept.

Script: `uv run --group eval python -m eval.scripts.lexical_kinship build`, then `report`; extract of 173,181 vectors (corpus lemmas plus the 200,000 most frequent general words), 98 MB, in data/processed/fasttext/.

## Result

Measured 2026-12-09 (eval/results/s10_lexical_kinship_20261209T164452Z.md, fields of 20 neighbours), with dec-weight-of-a-lexical-field-in-a-passage and rule-how-to-read-the-field-over-representation-test. Criterion met: the user judged the four lists, then asked for fields of 20 neighbours.

- 4,857 of the 4,933 lemmas with at least 3 occurrences have a vector.
- Light field: per passage it looks more frequent around 19 of 20 concepts (passages with a concept are longer, about 150 against 105 content words); weighted and standardized by work, it is significantly over-represented around none (q < 0.05). This part of the criterion is met.
- A plain ratio of rates is confounded by the works: a concept concentrated in one work inherits its vocabulary. The test now standardizes by work; before that, permutation and interval disagreed.
- First run, with 50 neighbours: groups read as fields separate the two test words: perception and percevoir (Matière et mémoire) and obligation (Les Deux Sources) go with virtuel only (q 0.003 and 0.014); action, possibilité and négation, justice and égalité go with possible only; réel and actuel go with both, more with virtuel.
- Neighbours carry the general sense: possible gives modal adjectives (concevable, réalisable), virtuel gives numérique and professionnel.
- Query words absent from the corpus: potentialité gives potentiel and possibilité; virtualisation gives virtualité and virtuel behind modern words; chimériquement has no vector.
- User's judgement (2026-12-09): image possible 15 of 20 (off: préférable, évident, utile, suffisant, suffit); image virtuel 16 of 20 (off: spatial, espace, permanent, professionnel); concept possible "extremely relevant"; concept virtuel 11 expected and 8 more coherent, only dépôt incongruous ("worth digging").
- Neighbours 21 to 50 add noise: function words for possible (est, tout, bien), unrelated adjectives for virtuel (musical, géant, américain), concept words for lumière (conscience, perception, vérité). Similarity falls slowly (possible 0.71 to 0.51, virtuel 0.64 to 0.42), so it does not mark a natural cut. Decided with the user: 20 neighbours, the agent removing off-topic ones (dec-weight-of-a-lexical-field-in-a-passage).
- With 20 neighbours (report 164452Z) the findings hold: light field over-represented around no concept; groups still separate the words. Around possible only: possibilité and négation (q 0.0008), fin, réalisation and création (q 0.003), exister, préexister and concevable (q 0.006), action and impulsion. Around virtuel only: obligation (q 0.005), perception (q 0.002), réaliser and actualiser (q 0.011), corps and homme (q 0.016). virtuel and réel go with both.
- The virtuel and réel field is over-represented around both words (possible 1.21, virtuel 1.46, each q 0.006), a bridge between them; the user found it corroborates the conclusions of their mémoire and opens new lines of thought.
- Cost: éclairer, 32nd neighbour of lumière, leaves the light field; the agent can widen a field when a known word is missing.
