# Ontology and graph

Status as of 2026-12-08. Derived from `brain/wiki/ontology/`; the memory is the source of truth.

## In place

Nothing is built. The design below comes from the audit of 2026-11-30 (ontology proposal), a proposal
under review.

## Proposed design

- **The passage is the anchor.** Every assertion points to at least one passage span with a verbatim
  quote. *Attested* relations can serve as evidence; *suggested* ones only guide exploration.
- **Schema v1.**
  - 8 types: work, person, concept, term, distinction, doctrine, thesis, image.
  - 9 relations: `definit`, `exprime`, `pole_de`, `critique`, `attribue_a`, `illustre`, `implique`,
    `mentionne`, `reprend`.
  - Each relation carries provenance: evidence, status, confidence, extraction run, model, prompt hash.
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
    terms; low weight, never evidence, never applied to a term used in a technical sense. Seeded, as
    suggestions, from a gloss and everyday paraphrases the agent writes for each term during extraction,
    and query-time matching (BGE-M3 is pretrained, so the query's per-token vectors find entry points
    directly). A French lexical resource is a last resort, added only if measurements show gaps;
  - antagonism, two typed relations traversed and labelled as contrasts, so a notion can be defined by
    what it is opposed to: distinctions (`pole_de`, a difference of nature between two poles) and
    `s_oppose_a` (concept to concept, contrary, attested only); Bergson against a rejected doctrine
    stays `critique`, also traversed as a contrast. Proximity candidates exclude antagonistic pairs
    (embeddings put opposites close together);
  - queries are linked before traversal: `lookup_terms` matches the query's token vectors against term
    occurrences (best matches, date-weighted for a period) and the query against label, gloss and
    paraphrases, and an MCP `lookup_terms` tool lets the agent restate the question in Bergson's
    vocabulary.
- **Diachrony** (decided on 2026-12-03): edges keep the dates of their evidence (text dates inside
  the two anthologies) and traversal can be restricted to a period; occurrence matches follow the period
  at hand: a hard filter when the question names a work, a soft date-gap weight for a vague period. Measured drift is a reading signal, never a reason to split a concept.
- **Storage.** `knowledge/` (YAML for entities, JSONL for relations) is the versioned source of truth;
  the graph index is derived from it.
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
  - Stable passage ids (phase 2).
  - The schema validated by the user.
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

Validation of the schema (a version with *Problem* as a type will be submitted before S4), the weekly review budget, and, only if
measurements show gaps, which French lexical resource could seed `proche_de` (licence, coverage).
