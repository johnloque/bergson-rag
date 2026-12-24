---
id: dec-ontology-v2-terms-and-affinity
type: decision
title: 'Ontology v2: terms and affinity'
summary: 'Fixed operations, open vocabulary: one Terme type (defined words only), one affinite relation
  with a mode, Courant merged into Doctrine.'
status: active
decided_on: 2026-12-16
supersedes:
- dec-two-level-ontology-v1-core-and-history-of-thought
rejected_options:
- separate Terme and Concept
- extracted porte_sur
- one relation per kind of affinity
- separate Doctrine and Courant
created: &id001 2026-12-16
updated: *id001
verified: unchecked
entities:
- brick-ontology-graph
- concept-attested-relation
- concept-mediatheque
- ms-phase6-ontology
sources:
- src-user-direction-on-precision-before-interpretation
- src-user-direction-on-simplifying-the-ontology
- src-user-direction-on-ending-line-by-line-review
---

## Context

Verdicts on S4 (exp-s4-extraction): the extractor coined concepts (« cerveau animal » is nowhere in the corpus, « avenir d'un être conscient » in one passage); `porte_sur` asks for a judgment of salience and gathers the only error of claude-2 and most omissions; outside `porte_sur` and arguments, 27 lines of 30 were right.

## Choice

What is fixed beforehand is the operations a text performs, never its vocabulary. Definitions: knowledge/schema.yaml (version 2), cues and examples in knowledge/bergson/annotation_guide.yaml.

- Extracted entities: Terme, Personne, Doctrine. Œuvre, Version and Édition come from the metadata.
- Terme: a word the corpus defines at least once, absolutely (`mentionne` in mode definition) or relatively to another (`affinite`, which is enough to create both ends). A form, not a meaning: senses are not told apart, they show work by work.
- `affinite`: symmetric, between two entities of the same type, `mode` identite, analogie, parente, difference or opposition. `analogie` (user) likens, `parente` ties without likening; it also takes the parallels stated as true that `illustre` excludes. `difference` is the default when contrariety is not clear. Nature or degree is not recorded (user): too specific to Bergson, a source of errors, and readable in the quote.
- Doctrine holds both the position and the group that holds it.
- `mentionne`: mode simple or definition. A definition is a kind of mention, so there is no separate `definit`. Simple mentions of terms are computed by a script, never extracted; they replace `porte_sur`.
- `attribue` also ties a Doctrine to a Personne (holder, founder or member alike), so schools can be recovered.
- `critique` targets a named holder only: the bounds of an anonymous view are a guess, and an extract with no identity leads nowhere in the graph.
- Other relations: `illustre`, `questionne` (posed or rejected), `renvoie_a`. Images, questions and views are extracts of the passage, not nodes.
- Computed, never extracted: simple mentions of terms and `proche_de`. Mention weights follow dec-ppr-propagation. They measure rarity, not what a passage is about: of the 17 `porte_sur` verdicts, « intuition intellectuelle », which the user judged no major subject of its passage (it may still be a Terme), gets the highest idf (6.99) and BM25 (10.81).
- Hesitation means no line: « les fervents de Dionysos » is no Doctrine (user).
- The extractor copies words and names no entity; a script groups them by lemma, reversibly. No cue, no attested line.
- Two lines on the same pair with different modes are no conflict: the pair shows its passages per mode.
- Kept from v1: the two levels, the passage as anchor with a verbatim quote, `locuteur`, evidence.jsonl append-only, derived status, patches.jsonl (now keyed by passage, relation and words).

## Alternatives

- Terme and Concept apart: rejected, deciding which words are concepts is already an interpretation.
- One relation per kind of affinity (Distinction, `s_oppose_a`, `apparente_a`, `exprime`): rejected, the kinds are easily confused; a wrong mode costs less than a wrong relation.
- Courant apart from Doctrine, on identity criteria (src-guarino2002ontoclean): the argument holds, but resolving « le mécanisme » and « les mécanistes » costs more than it brings.

## Consequences

- Dropped: Organisation, Discipline, `implique`, `repond_a`, `releve_de`, `membre_de`, `fondateur_de`. « Which field » is no longer a graph query; who belongs to which school is recovered through `attribue`, without telling founder from member.
- Vaguer on purpose: ambiguous words (image) stay one node, and the agent sorts their senses from the passages.
- Verdicts carried over by eval/s4/convert_v1.py to eval/s4/verdicts_v2.jsonl.
- Whether this graph beats co-occurrence plus contrast cues, without an LLM, is unproven: exp-s9-graph-queries.

## After the verdicts on claude-3 (2026-12-16)

- An end is the shortest phrase of the passage that names the thing. It stays verbatim: the user's examples (« alpiniste », « verre d'eau sucrée ») need no rewording, and the script handles plural and singular.
- A phrase whose referent is not identified (« la conception nouvelle ») is no end.
- A general statement of what a thing is counts as a definition (« Toute action est un empiétement sur l'avenir », accepted).
- An `attribue` line whose extract states a view keeps the locuteur `rapporte` (accepted). Persons and doctrines keep their simple mentions.
- A word the passage does not define is not extracted there. One defining or relating passage anywhere is enough to make it a Terme, then its mentions are computed everywhere. Checked: simultanéité (bergson_1888_EDIC_s3_p19), succession (bergson_1888_EDIC_s5_p22, against simultanéité), avenir (bergson_1919_ES_s1_p6, against passé), fabriquer (bergson_1907_EC_s4_p76). For outil no clear definition was found by word search. « fabrication » and « fabriquer » have different lemmas: the script must also join a noun to its verb, or leave them apart.
- This depends on extracting the defining passages: on a partial extraction such words are missing.
- No rule against occasional phrases (« conversion brusque de l'attention », one passage): a term found in one passage links nothing else, so it costs little.
- The graph does not resolve « un travail antérieur »; the agent may, as its own inference.

## Salient words never defined (agreed on 2026-12-16)

The user asks how salient words can become terms with no definition (« outil »). Agreed: a second, computed way in, for nouns unusually frequent in one section against the rest of the corpus (log-likelihood). It creates a node and its computed mentions, never a relation. One-off measure (spaCy nouns, 55 sections, at least 5 occurrences in the section, G2 of 30 or more): 554 of 5,285 nouns, with simultanéité, avenir, succession and fabrication among them, also chose and point, which a low idf weakens. « outil » stays out (21 occurrences, 15 passages): the salient word there is « instrument », 34 times in section 4 of L'Évolution créatrice.

Formula: for a noun seen a times among the n nouns of a section and b times among the m others, with expected counts Ea = n(a+b)/(n+m) and Eb = m(a+b)/(n+m), G2 = 2(a ln(a/Ea) + b ln(b/Eb)). The user suggests a higher threshold. Starting setting: a of 5 or more, G2 of 50 or more, and a rate at least 3 times that of the rest, since G2 alone grows with frequency. It keeps 287 nouns and drops chose (ratio 1.9) and point (2.5); G2 of 30 is about the 5 % level after Bonferroni over nouns times sections. It also drops fabrication (34), which its verb, defined, can bring back. Nouns only: « possible » or « virtuel » enter by definition or affinity. Words come in clusters, so G2 overstates significance: it is a sorting rule, not a proof.

Raw frequency (question of the user, 2026-12-16): neither divided out of G2 nor a way in by itself. G2 divided by the count ranks pragmatisme, trièdre, valse and grimace first, and durée 839th; the rate ratio already corrects for frequency, next to G2. Of the 150 most frequent nouns, 87 pass; the 63 dropped are mostly fillers (chose, point, fois, cas, manière), with real notions evenly spread among them (idée, forme, nature, mécanisme, attention, volonté), left to the definition and affinity ways in.
