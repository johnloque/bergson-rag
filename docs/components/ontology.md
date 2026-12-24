# Ontology and graph

Status as of 2026-12-14. Derived from `brain/wiki/ontology/`; the memory is the source of truth.

## In place

Nothing is built. The design below comes from the audit of 2026-11-30 (ontology proposal), a proposal
under review.

## Proposed design

- **The passage is the anchor.** Every assertion points to at least one passage span with a verbatim
  quote. *Attested* relations can serve as evidence; *suggested* ones only guide exploration.
- **Schema v1, two levels** (decided on 2026-12-14, replaces the 8 types of the audit).
  - Core, for any text of the media library: Œuvre, Version, Édition, Personne, Organisation, Concept,
    Terme; relations `auteur_de`, `partie_de`, `version_de`, `edition_de`, `mentionne`, `definit`, `exprime`,
    `renvoie_a`, `apparente_a`, `proche_de`. A passage is a fragment of a Version.
  - History of thought: Doctrine, Courant, Thèse, Argument, Problème, Distinction (mode: nature, degree, other),
    Illustration, Discipline; relations `pole_de`, `s_oppose_a`, `critique`, `attribue_a`, `implique` (doctrine
    only), `illustre`, `pose`, `repond_a`, `recuse`, `membre_de`, `fondateur_de`, `soutient`, `premisse_de`,
    `conclut`, `objecte_a`, `releve_de`.
  - A Courant named relative to the time of writing ("contemporary psychology") is anchored to the date of its
    evidence; a name for both a content and its followers gives a Doctrine and a Courant.
  - Grounded in AIF (arguments go through a scheme node), OntoClean (Courant and Doctrine have different
    identity criteria; Agent is a role) and LRMoo (work, expression, manifestation). Bergson appears only in
    the instances and in the language-specific cue lists.
  - Each relation carries provenance: evidence, status, confidence, extraction run, model, prompt hash. Each
    piece of evidence also carries its date and its `locuteur` (`auteur`, or `rapporte` with who). One relation
    can gather both kinds; an author who reports a view to reject it and asserts it elsewhere sends the
    relation to review.
- **Graduated validation.**
  - A relation is accepted automatically only if:
    - its quote is verbatim;
    - its ends have valid types and resolve to a single entity;
    - it carries an explicit cue or is attested in several passages;
    - it comes out of at least 2 of 3 extractions;
    - it conflicts with no validated relation.
  - The other cases go to a review queue, in batches of 20 sorted by impact.
  - A random sample audit with Wilson bounds checks precision.
  - Corrections are declarative patches.
- **Proximity and distinction layer** (decided on 2026-12-03), so that traversal does not depend on
  a rigid terminology:
  - equivalence: two terms expressing the same concept (`exprime`), extracted by the agent on explicit
    cues ("c'est-à-dire", "ce que nous appelions"), with the sense decided passage by passage;
  - `apparente_a` between concepts: attested when extracted with a cue, otherwise suggested from
    candidates computed without an LLM (occurrence-level BGE-M3 similarity, co-occurrence), then
    sampled for review; suggested edges only guide traversal. Comparisons are made occurrence by
    occurrence (decided on 2026-12-04), not between mean profiles, so contextual vectors handle senses
    without a sense inventory; a probe on *durée* and *image* shows they separate Bergson's sense from
    everyday uses. A suggestion is
    explained by its closest occurrence pairs and shared neighbouring words, not by attention weights;
  - `proche_de` between terms: ordinary-language proximity, to link the user's wording to Bergson's
    terms; low weight, never evidence, no review. Since 2026-12-08 these links are the nearest neighbours of
    each lemma in pretrained fastText vectors, the same in every passage;
  - antagonism, two typed relations traversed and labelled as contrasts, so a notion can be defined by
    what it is opposed to: distinctions (`pole_de`, a difference of nature between two poles) and
    `s_oppose_a` (concept to concept, contrary, attested only); Bergson against a rejected doctrine
    stays `critique`, also traversed as a contrast. Proximity candidates exclude antagonistic pairs
    (embeddings put opposites close together);
  - queries are linked before traversal by `lookup_terms` (revised on 2026-12-09): a corpus term named in the
    question is matched by its ColBERT vector there against its occurrences in Bergson's sense (best matches,
    date-weighted for a period), never by the question's sentence vector; a word absent from the corpus goes
    through its fastText neighbours, low weight, pruned by the agent; the question's words are also matched
    against labels, glosses and paraphrases. The matches are the term entry points of the propagation. An MCP
    `lookup_terms` tool shows them to the agent, which can restate the question in Bergson's vocabulary; they
    never expand the normal search.
- **Diachrony** (decided on 2026-12-03): edges keep the dates of their evidence (text dates inside
  the two anthologies) and traversal can be restricted to a period; occurrence matches follow the period
  at hand: a hard filter when the question names a work, a soft date-gap weight for a vague period. Measured drift is a reading signal, never a reason to split a concept.
- **Vectors** (decided on 2026-12-08). BGE-M3 gives meaning in context, fastText general kinship between words.
  - When the graph is built, they create the links that do not depend on the question; at query time they
    give the entry points. The graph keeps the links, never the vectors.
  - Passage vectors stay in the current Qdrant collection. Vectors of the occurrences of ontology terms go to a
    second one, after S4. fastText vectors, one per lemma, are a small file loaded in memory.
  - The normal search is not expanded with neighbours: kinship is a separate tool for the agent, and fastText
    turns a word into a list of words before a structured query.
- **Lexical fields** (decided on 2026-12-09). A field is a seed word and its 20 nearest lemmas, pruned by the agent; each word weighs its
  similarity to the seed times its idf. Passages are ranked by BM25 over the field. A field goes with a concept
  if its weighted rate, standardized by work, is higher in passages with the concept, by a permutation test on
  passages within each work, with a bootstrap interval and Benjamini-Hochberg correction.
  - Frequencies come from counts on the `mentionne` links, concordances from the lemma files.
- **Propagation** (decided on 2026-12-08). `r = a·s + (1 − a)·Pᵀ·r`, repeated until stable.
  - `s`, total 1 (revised on 2026-12-09): passages closest to the question by the BGE-M3 dense vector, and terms
    named in the question whose ColBERT vector there is close to their occurrences in Bergson's sense. A
    sentence vector is never compared with occurrence vectors. A question word absent from the corpus enters
    through its fastText neighbours, with a low weight, after the agent has removed off-topic ones. `a`: share that returns to them at each step,
    0.5 as in HippoRAG.
  - `P`: fixed share per link type, `mentionne` 0.60, attested relations 0.25, suggested `apparente_a` 0.10,
    `proche_de` 0.05; shares of absent types are redistributed.
  - Inside a type: rarity of the term (passage to term), `log(1 + occurrences)` (term to passage), fastText
    similarity over 20 neighbours (word to word).
  - These values are starting points to test in S6, not results. The score means "linked to", not "in agreement
    with", so the link types followed are returned too.
  - Settings: one versioned file for all values; the user and the agent only choose a mode (close, balanced,
    exploratory), which changes `a`. Each result records its settings.
- **Storage.** `knowledge/` is the versioned source of truth (YAML for entities); the graph index is
  derived from it. Format decided on 2026-12-14:
  - `knowledge/<corpus>/evidence.jsonl`, append-only, one line per passage, relation and extraction run: relation, ends,
    stable passage id, verbatim quote, `locuteur` (and who is reported, with the cue), run, model, prompt
    hash, confidence;
  - relations and their status are not stored: the index groups evidence by `(relation, from, to)` and
    the validation rules recompute the status; dates are derived from passage to work;
  - `patches.jsonl`: declarative human corrections keyed by `(passage, relation, from, to)`, overriding
    the computed result.
- **Extraction.** It may be done by the connected agent (decided on 2026-12-02) through a
  `propose_relations` tool that writes into the review queue under the same rules. `mentionne` and
  terms can be pre-annotated without an LLM.

## To implement

- **Spikes.**
  - S4: auto-acceptance rate and precision of extraction on 40 passages, including the polarity traps
    and the equivalence cues.
  - S6: personalized PageRank over a minimal graph built without an LLM, with and without proximity
    edges and distinction paths. Default graph (decided on 2026-12-04): passages are nodes linked to every
    term they mention and seeded by their dense score, with IDF-like node weighting; compared with PPR
    over concept relations only, and PPR itself compared with text-only and direct-neighbour baselines.
  - S9, after S4: structured graph queries written by the agent (conditions on relations, works and counts), which
    complement the association by PageRank. Three research subjects, search alone against search plus graph, judged
    blind by the user. LadybugDB is the candidate tool, read-only, next to Qdrant.
  - S10: fastText neighbours as semantic fields, from an image and from a concept (*possible*, *virtuel*). Run on
    2026-12-09, criterion met: the user judged the image lists 15 and 16 relevant of 20, the concept lists
    19 of 20 (*virtuel*) and very relevant (*possible*). Fields hold 20 neighbours, pruned by the agent. Weighted and standardized by work, the light field is
    over-represented around no concept; groups of words read as fields separate *possible* from *virtuel*. The
    grouping is to become an agent tool.
  - GLiNER: LLM-free spotting of candidate terms in French, compared with the agent's extraction.
  - S4 also estimates extraction recall by capture-recapture over 3-4 heterogeneous extractors, without
    human annotation.
- **Phase 6.**
  - Validate the schema with the MATTER cycle (decided on 2026-12-04): written definitions, open labels
    mapped by embedding shortlist and definitions, kappa and confusion matrix, revision until stable.
  - Build the gazetteers; run extraction, the status rules and the review queue.
  - Start with *L'Évolution créatrice* and *La Pensée et le mouvant*.
  - Target: auto precision ≥ 0.90 and a review queue of 300 items at most.
- **Phase 7.** An `associate` tool: personalized PageRank over auto and validated relations, returning
  the evidence passages, optionally fused with `search`.
- **Prerequisites.**
  - Written definitions (step 1 of the MATTER cycle), validated on 2026-12-14: generic in
    `knowledge/schema.yaml`, cues and examples in `knowledge/bergson/annotation_guide.yaml`.
  - A review budget.

**Out of scope for now** (decided on 2026-12-08): comparing the prose with other philosophers, and encoding
punctuation or sentence length.

## Risks and limitations

- **Polarity.** Negations and concessions (e.g. ES p. 117) must be sent to review.
- **Quotations not marked up.** A thesis Bergson reports can be attributed to him.
- **Footnotes absent.** References to scholars are largely lost.
- **Over-extraction** of trivial concepts.
- **Interpretive anachronism.**

## Open questions

The weekly review budget.
