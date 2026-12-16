---
id: dec-two-level-ontology-v1-core-and-history-of-thought
type: decision
title: 'Two-level ontology v1: core and history of thought'
summary: 'A core for any media-library text and a history-of-thought level with Doctrine, Courant,
  Thesis, Argument, Problem and Discipline.'
status: superseded
decided_on: 2026-12-14
created: &id001 2026-12-14
updated: 2026-12-16
verified: unchecked
entities:
- brick-ontology-graph
- concept-mediatheque
- concept-attested-relation
- ms-phase6-ontology
rejected_options:
- one type for Courant and Doctrine
- falseness of a problem as an attribute
- implique between theses
- a single Édition entity
- Fait, Cas, Personnage, Controverse, Interprétation, Période, Lieu, Événement as types
- influence relation
sources:
- src-user-direction-on-the-two-level-ontology
- src-audit-02-ontology-proposal
- src-chesnevar2006aif
- src-guarino2002ontoclean
- src-bekiari2024lrmoo
- src-buckner2011inpho
---

## Context

Replaces the proposal dec-ontology-v1 (audit 02, 8 types, 9 relations), which assumed one Bergson corpus. The media library needs a core shared by any text, and a domain level for the history of thought in general, not Bergson (dec-retrieval-engine-reusable-for-the-whole-media-libr). Kept from audit 02: the passage as anchor with a verbatim quote, attested vs suggested relations, graduated validation, declarative patches, schema versioning. Bergson appears only in the instances and in the cue lists, which depend on the language and belong to the corpus configuration.

## Choice

**Core (any text of the media library).**
- Types: Œuvre, Version (the text in one language and state; LRMoo's Expression, renamed on 2026-12-14 as too ambiguous), Édition (publication and pagination), Personne, Organisation, Concept, Terme. A passage is a fragment of a Version and anchors every assertion.
- Relations: `auteur_de` (Personne or Organisation to Œuvre), `partie_de` (Œuvre to Œuvre: an anthology text), `version_de` (Version to Œuvre), `edition_de` (Édition to Version), `mentionne` (Passage to Personne, Organisation, Œuvre or Concept, with a `mode`), `definit` (Passage to Concept), `exprime` (Terme to Concept, decided per passage), `renvoie_a` (Passage to Passage or Œuvre, dates checked), `apparente_a` (Concept to Concept), `proche_de` (Terme to Terme, never evidence).
- Every relation keeps the provenance of audit 02. Each piece of evidence (one passage) also carries its date and its `locuteur`: `auteur` (the author asserts in their own name) or `rapporte` (the author sets out someone else's view, with who, e.g. Zeno or "les mécanistes"). The locuteur belongs to the evidence, not to the relation: one relation can gather evidence of both kinds.
- Mixed evidence. Same content, both locuteurs, and the author agrees ("comme l'a montré X"): two holders, each attested by its own passages, no conflict. The author reports a view to reject it and elsewhere asserts it: the relation goes to review; the dates tell a change of mind from a concession or an extraction error. Answers on "what the author thinks" use `auteur` evidence first; `rapporte` evidence is cited as the other's view. Quotation marks do not settle the locuteur (dec-corpus-quotations-untagged): it comes from cues (selon, dit-on, on objectera) and stays reviewable.

**History of thought (domain level).**
- Types: Doctrine (a body of theses), Courant (a historical movement or school), Thèse, Argument, Problème, Distinction (with a `mode`: nature, degree, other, unstated), Illustration (example, metaphor, thought experiment), Discipline.
- Relations: `pole_de` (Concept to Distinction), `s_oppose_a` (Concept to Concept, attested only), `critique` (Passage, Thèse or Agent to Doctrine, Courant, Thèse, Agent or Problème), `attribue_a` (Thèse or Argument to Agent, Doctrine or Courant), `implique` (Doctrine to Thèse or Concept), `illustre` (Illustration to Concept, Thèse or Problème; Problème added on 2026-12-14), `porte_sur` (Thèse, Problème or Doctrine to Concept, added on 2026-12-14 from S4: without it an unargued thesis of the author is unreachable from its concepts), `pose` (Passage to Problème), `repond_a` (Thèse or Doctrine to Problème), `recuse` (Passage to Problème: declared false, ill-posed or insoluble), `membre_de` (Agent to Courant), `fondateur_de` (Personne to Courant, added on 2026-12-14; the founder is not thereby a member), `soutient` (Courant to Doctrine or Thèse), `premisse_de` (Thèse to Argument), `conclut` (Argument to Thèse), `objecte_a` (Argument to Thèse or Argument), `releve_de` (Problème, Thèse, Concept or Doctrine to Discipline).
- "Agent" names the union of Personne and Organisation in relation domains; it is a role, not a type (src-guarino2002ontoclean).
- Definitions, cues and examples: generic in knowledge/schema.yaml, per corpus in knowledge/<corpus>/annotation_guide.yaml.
- Rules: a Courant is attested only when the text names a group ("les Kantiens", "l'école anglaise"); a label from secondary literature stays suggested. A field named as holder of theses is a Courant; a group named relative to the time of writing ("la psychologie contemporaine") is anchored to the date of its evidence, so the same words in different periods name different Courants. A name for both a content and its followers gives a Doctrine and a Courant linked by `soutient`. Membership of an organisation has no relation for now; practices (rites, exercises) have no type for now; fictional and mythological names are not Personnes. An Argument is created only on an explicit marker (car, donc, puisque, objection) and goes to review until S4 has measured precision. Rebut and undercut are not extracted: they derive from `objecte_a` (src-chesnevar2006aif).

**Storage (format for phase 6 and S4).**
- `knowledge/<corpus>/evidence.jsonl` (per corpus since 2026-12-14, next to the corpus's annotation guide): one line per piece of evidence, i.e. per passage, relation and extraction run: `relation`, `from`, `to`, `passage` (stable passage id), `quote` (verbatim, checked again after any reingestion), `locuteur`, `rapporte` (an entity id, when reported), `indice` (the cue that settled the locuteur), `run`, `model`, `prompt_hash`, `confidence`. Append-only: an extraction never rewrites a line.
- A relation is not stored: it is the group of evidence lines sharing `(relation, from, to)`, built with the derived index. Its status (attested, suggested, in review) is not stored either: the graduated-validation rules recompute it; "2 of 3 extractions" counts distinct `run`s.
- The date is not copied: it is derived passage → expression → work, with each text's own date inside the anthologies, from the corpus metadata.
- `knowledge/<corpus>/patches.jsonl`: declarative human corrections (set the locuteur of a piece of evidence, reject a relation), keyed by `(passage, relation, from, to)` so they survive a new extraction; they override the computed result.
- The derived graph index gives each edge its evidence counts per locuteur, its date range and its computed status, and sends mixed evidence to review.

Amended on 2026-12-15 by dec-the-ontology-holds-no-interpretation: arguments no longer extracted, no These for the author's own theses, `porte_sur` also from a passage.

## Alternatives

- One type for Courant and Doctrine: rejected, their identity criteria differ (members vs content), so neither can subsume the other (src-guarino2002ontoclean).
- Falseness of a problem as an attribute: rejected, it is someone's judgment, hence a relation (`recuse`).
- `implique` between theses: replaced by an Argument with one premise, since AIF forbids claim-to-claim links without a scheme node (src-chesnevar2006aif).
- One Édition entity: split into Version and Édition so that translations are other versions of the same work (src-bekiari2024lrmoo).
- Rejected for now by the user: Fait or Cas, Personnage, Controverse, Interprétation, Période, Lieu, Événement; also `influence`, which InPhO draws from encyclopedias, not primary texts (src-buckner2011inpho).

## Consequences

- Validated by the user on 2026-12-14, including the three changes drawn from the reading (src-user-direction-on-the-two-level-ontology); answers q-ontology-schema-validation. The protocol of dec-schema-canonicalisation-protocol may still revise types and relations before phase 6.
- Against the subjects of exp-s9-graph-queries: possibility and virtuality, and metaphysical chimeras, are expressible; how Bergson writes is not (dec-form-analysis-out-of-scope).
- Not read: src-grenon2011philo and src-garbacz2016challenges (no access); they may still amend this schema.

2026-12-16: superseded by dec-ontology-v2-terms-and-affinity, which keeps the two levels and the evidence storage.
