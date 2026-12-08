---
id: exp-s10-lexical-kinship
type: experiment
title: 'Spike S10: kinship between words with fastText'
summary: Do the fastText neighbours of a lemma give usable semantic fields, from an image and from a concept?
status: planned
created: &id001 2026-12-08
updated: *id001
verified: unchecked
entities:
- stack-fasttext
- brick-ontology-graph
sources:
- src-user-direction-on-lexical-kinship
- src-grave2018fasttext
tests:
- stack-fasttext
- dec-semantic-proximity-layer
---

## Question

A field is the neighbourhood of a word, computed on demand, not an object to build. Is that enough to work at corpus scale?

## Protocol

One fastText vector per noun, verb and adjective of the corpus, kept in a small file outside git; counts come from the existing lemma files. Two uses, shown to the user on "possible" and "virtuel":

- from an image: neighbours of one or several words, then the passages and concepts where they occur, per work;
- from a concept: words over-represented around it, compared with passages of the same work without it, then ordered by kinship.

Control for passage length: in a first try the light field looked over-represented around every concept tested.

## Result

Planned. First try on 2026-12-08, script not kept, 4,900 lemmas with at least 3 occurrences: 96% have a vector. Neighbours of lumière: lueur, obscurité, clarté, éclairage, with éclairer 32nd; monter and descendre are neighbours, so opposites must be counted separately; périphérie attracts ville, a modern use.
