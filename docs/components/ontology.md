# Ontology and graph

Status as of 2026-12-28. Derived from `brain/wiki/ontology/`; the memory is the source of truth.

## In place

One use: the schema (`knowledge/schema.yaml`) is the closed list of the relations an agent may write in the trace of an
inquiry. The server refuses any other, and any quote that is not in the passage; it does not judge the reading. No graph
of the whole corpus exists or is planned. That these relations improve the answers is not established: they make an
inquiry checkable. `knowledge/bergson/annotation_guide.yaml` is kept as an archive of the trials.

| Part | Real status |
|---|---|
| Schema v2 (`knowledge/schema.yaml`) | Built and in use, validated by the user on 2026-12-28; tested on ten passages |
| Check of the relations (`src/trace/`, `tests/test_schema.py`) | Built: closed list of relations, quote checked word for word |
| Expressions of several words | Built (901), served by `lexical_field` |
| Computed Termes, matching in the query and the passages | Not built, not a priority |
| Graph over the whole corpus, its extraction and its automatic validation | **Abandoned** (graph on 2026-12-17, validation rules on 2026-12-28) |
| Personalized PageRank, the `associate` tool, spike S6 | **Abandoned** on 2026-12-17, S6 never run |

The design below is mostly history: it comes from the audit of 2026-11-30 and the trials that followed.

## Design (history, except the graph built at query time)

- **Graph built at query time** (decided on 2026-12-17, after S9). No graph over the whole corpus and no
  PageRank. The agent builds a graph for each question, from the passages it reads, as the trace of its reasoning:
  relations the text states, each with its quote, kept apart from the agent's own moves (which question led to which
  search, which passage raised which tension). A question tree, always tied to the user's question, goes with it.
  Entry points come from search and four tools (`uses_by_work`, `cooccurrence`, `lexical_field` and
  `sort_uses`, served; decided on 2026-12-18): fastText kinship, lexical fields both ways (from a term and
  from a concept, S10), co-occurrence and BGE-M3 token vectors (uncorrected, they sorted *virtuel* by number, not
  by sense: a correction by form is an option, and the agent judges the groups). The aim is the preliminary work of a doctoral student. The schema, validation and vector items below now apply to
  this graph; what is said of traversal and propagation is kept as history.
- **Co-occurrence with specificity** (decided on 2026-12-17): served since 2026-12-18 as `cooccurrence`, partners or
  pairs scored by log-likelihood over the corpus's sentences and again within each work, no LLM (see
  `architecture.md`). The contrast and likeness cues of S9 are not in it. To judge in a dialogue.
- **The passage is the anchor.** Every assertion points to at least one passage span with a verbatim
  quote. *Attested* relations can serve as evidence; *suggested* ones only guide exploration.
- **No interpretation** (decided on 2026-12-15). Only what the text makes indisputable is extracted: no
  arguments, no theses of the author, abstention when in doubt. The agent interprets the passages found.
- **Schema v2** (decided on 2026-12-16, replaces v1 of 2026-12-14; validated on 2026-12-28). The operations are
  fixed beforehand, the vocabulary never is.
  - Extracted entities: Terme, Personne, Doctrine. Œuvre, Version and Édition come from the metadata.
  - A Terme is a word the corpus defines at least once, absolutely (`mentionne` in mode definition) or relatively to another
    (`affinite`), or a noun unusually frequent in one section (log-likelihood of 50 or more, rate at least 3 times
    that of the rest; computed, agreed on 2026-12-16). It is a form, not a meaning: its senses show in its passages, work by work.
  - `affinite` links two entities of the same type, with a mode: identite, analogie, parente, difference or opposition.
    The kind of difference (nature, degree) stays in the quote.
  - Doctrine covers a position and the group that holds it (« le mécanisme », « les mécanistes »).
  - `mentionne` is simple or a definition. `attribue` ties a quoted view or a Doctrine to its holder; `critique`
    targets a named holder. Other relations: `illustre`, `questionne` (posed or rejected), `renvoie_a`.
    Images, questions and views are extracts of the passage, not nodes.
  - Computed, never extracted: simple mentions of terms (weights: see Propagation) and `proche_de`. These weights
    measure rarity, not what a passage is about.
  - The extractor copies words of the passage; a script groups them by lemma, reversibly. Without an explicit
    cue, a line is at best suggested.
  - Each line keeps its quote, cue, `locuteur` (`auteur`, or `rapporte` with who), run, model and prompt hash.
- **Graduated validation** (made for a graph of the whole corpus; not applied to the relations of a trace).
  - A relation is accepted automatically only if:
    - its quote is verbatim;
    - its ends have valid types and resolve to a single entity;
    - it carries an explicit cue or is attested in several passages;
    - it comes out of two independent extractions (agreed on 2026-12-16, dropped on 2026-12-26);
    - it conflicts with no validated relation.
  - The other cases are only suggested. There is no review queue: the user reviews no more lines (decided on
    2026-12-16). Lines already reviewed serve as a regression set.
  - Corrections, when someone meets an error, are declarative patches.
- **Proximity and distinction layer** (decided on 2026-12-03), so that traversal does not depend on
  a rigid terminology:
  - `affinite` in mode identite or parente: attested when extracted with a cue, otherwise suggested (parente
    only) from candidates computed without an LLM (occurrence-level BGE-M3 similarity, co-occurrence), then
    sampled for review; suggested edges only guide traversal. Comparisons are made occurrence by occurrence,
    so contextual vectors handle senses without a sense inventory;
  - `proche_de` between terms: ordinary-language proximity, to link the user's wording to Bergson's
    terms; low weight, never evidence, no review. Since 2026-12-08 these links are the nearest neighbours of
    each lemma in pretrained fastText vectors, the same in every passage;
  - `affinite` in mode difference or opposition, attested only, traversed and labelled as a contrast, so a notion can be
    defined by what it is opposed to. Embeddings put opposites close together, so these modes are never suggested;
  - queries are linked before traversal by `lookup_terms` (revised on 2026-12-09; absorbed by `lexical_field` from a
    term on 2026-12-18, what follows is the earlier design): a corpus term named in the
    question is matched by its ColBERT vector there against its occurrences in Bergson's sense (best matches,
    date-weighted for a period), never by the question's sentence vector; a word absent from the corpus goes
    through its fastText neighbours, low weight, pruned by the agent; a corpus word that is no Terme returns both its own
    passages and its nearest Termes (agreed on 2026-12-16); the question's words are also matched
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
- **Propagation** (decided on 2026-12-08, abandoned on 2026-12-17): personalized PageRank restarting from the
  question, with a fixed share per link type and named modes. Dropped with the graph over the whole corpus: on a
  small graph built by the agent it mostly returns the seeds and confirms the agent's own links.
- **Storage.** `knowledge/` is the versioned source of truth (YAML for entities); the graph index is
  derived from it. Format decided on 2026-12-14:
  - `knowledge/<corpus>/evidence.jsonl`, append-only, one line per passage, relation and extraction run: relation, ends,
    stable passage id, verbatim quote, `locuteur` (and who is reported, with the cue), run, model, prompt
    hash, confidence;
  - relations and their status are not stored: the index groups evidence by `(relation, from, to)` and
    the validation rules recompute the status; dates are derived from passage to work;
  - `patches.jsonl`: declarative human corrections keyed by `(passage, relation, from, to)`, overriding
    the computed result (keyed by the words of the ends since schema v2).
- **Extraction.** It may be done by the connected agent (decided on 2026-12-02) through a
  `propose_relations` tool that writes into the review queue under the same rules. `mentionne` and
  terms can be pre-annotated without an LLM.

## To implement

- **Spikes.**
  - S4, closed on 2026-12-18: precision 0.86 (25 of 29 lines, Wilson 0.69 to 0.95), under the 0.90 target, on a
    sample too small to settle it. Passages 31-40 were not run: the user gives no more verdicts and the corpus is no
    longer extracted as a whole. Details below.
  - S6 (PageRank over a minimal graph): closed without being run, PageRank dropped on 2026-12-17.
  - S9, before any larger extraction (revised on 2026-12-16; search alone, with co-occurrence plus contrast
    cues, with the v2 graph; ten complex questions,
    `eval/s9/questions.yaml`): structured graph queries written by the agent (conditions on relations, works and counts), which
    complement the association by PageRank. Three research subjects, search alone against search plus graph, judged
    blind by the user. LadybugDB is the candidate tool, read-only, next to Qdrant.
    Pilot run on 2026-12-16 on C01, C02 and C10 (`eval/s9/`), without LadybugDB or PageRank: a pool of 118 passages,
    two independent extractions (agreement 0.74 to 0.80; 888 distinct lines, 432 attested), nine answers checked by
    agents that did not know the condition. Both link tools were limited to the pool, so the pilot
    tests splitting and grouping, not the discovery of passages. The user's blind preferences: co-occurrence slightly on
    C02, graph clearly on C10, shared on C01. The graph does not clearly beat co-occurrence.
    A rerun of C02 and C10 (three repeats, partners ranked by specificity, lists of words) shows no advantage of either
    link tool over search alone on the two features looked at. Decided on 2026-12-17: no larger extraction,
    co-occurrence kept as a candidate, graph built at query time.
  - S10: fastText neighbours as semantic fields, from an image and from a concept (*possible*, *virtuel*). Run on
    2026-12-09, criterion met: the user judged the image lists 15 and 16 relevant of 20, the concept lists
    19 of 20 (*virtuel*) and very relevant (*possible*). Fields hold 20 neighbours, pruned by the agent. Weighted and standardized by work, the light field is
    over-represented around no concept; groups of words read as fields separate *possible* from *virtuel*. The
    grouping is the concept mode of `lexical_field`, served since 2026-12-18.
  - GLiNER: dropped on 2026-12-17 without being run; multi-word terms go to a statistical method.
  - BGE-M3 token vectors (approved on 2026-12-17): computed on demand for the occurrences of *possible* in MM, EC
    and PM, do their groups match senses the user recognises? If not, no occurrence collection is built. Protocol and
    success rule fixed before the run (313 occurrences, k-means, control by a determiner rule). Run on 2026-12-17
    (`eval/token_senses/`), judged a success at the threshold: two groups, *possible* raised to a concept (6-7 of 8
    contexts fit) and the everyday *possible* of fixed phrases (5-6 of 8), a split finer than nominalisation. The
    determiner control (281/313 = 89.78 %) is weak: both groups are mostly adjectival. Kept as an agent tool that
    sorts a term's uses in context, computed on demand (20 s for 313 occurrences). Served
    since 2026-12-18 as `sort_uses`; on *possible* too the groups partly follow number (57 of 71 plurals in the second). Corrected
    by form, the smaller group gathers the *possible* set against the real and the predicate (*n'est possible que si*).
    Neither corrected cut, on *virtuel* or *possible*, is clearer than a cloud without groups, though both can be read.
  - Recall by capture-recapture over 3-4 heterogeneous extractors was planned in S4 and not measured.
  - S4 started on 2026-12-14: 40 passages drawn (`eval/s4/passages.yaml`); a first run by the agent on 10 of
    them (33 lines, all valid) was reviewed on 2026-12-15: theses and arguments were the weak part, hence the
    no-interpretation rule. On a second run, 20 of 21 reviewed lines were right. The 53 verdicts are carried
    over to schema v2 in `eval/s4/verdicts_v2.jsonl`.
  - First test of schema v2 on 2026-12-16: two independent runs on passages 21-30 (29 and 25 lines) agree at 0.81,
    with no mode conflict on the 12 `affinite` pairs found by both. Same model and prompt, so this measures
    repeatability, not precision. The user then judged 29 of the 32 distinct lines: 25 right (0.86, Wilson interval 0.69 to
    0.95), 18 of 20 among those found by both runs (`eval/s4/score.py`). Rules corrected since: shortest phrase as
    label, no phrase without an identified referent, one line per image.
- **Phase 6, terms and schema.** No extraction over the whole corpus (removed on 2026-12-17): relations are
  extracted only at query time. The schema v2 definitions are in use, validated on 2026-12-28. The multi-word terms are computed at ingestion
  since 2026-12-18 (901 expressions, see `architecture.md`), each linked to its head word and its modifier by a
  computed relation, never evidence. Remaining, no longer a priority (2026-12-26): the computed Termes, and the matching
  of this vocabulary in the query and in the passages returned. The rule for attested lines (two agreeing runs) is
  dropped: the agent reads once, for one question. Target: no relation without a verbatim quote.
- **Phase 7, agent harness** (replaces the `associate` tool; started on 2026-12-17): the typology of queries, the
  trace (question tree and graph built at query time) and the reasoning loop with its counter-check and stopping rule
  are in place (see `generation.md`). The four tools beyond search are served since
  2026-12-18. What remains is in `docs/ROADMAP.md`.
- **Prerequisites.**
  - Written definitions (step 1 of the MATTER cycle): v2 tested on ten passages and validated on 2026-12-28. Generic in
    `knowledge/schema.yaml`, cues and examples in `knowledge/bergson/annotation_guide.yaml`.

**Out of scope for now** (decided on 2026-12-08): comparing the prose with other philosophers, and encoding
punctuation or sentence length.

## Risks and limitations

- **Polarity.** Negations and concessions (e.g. ES p. 117) are easily misread: the relation needs an explicit cue.
- **Quotations not marked up.** A thesis Bergson reports can be attributed to him.
- **Footnotes absent.** References to scholars are largely lost.
- **Over-extraction** of trivial concepts. The S9 pilot gives about 6 lines per passage, and the two runs agree least on
  `illustre`.
- **Denounced confusions.** When the author rejects a confusion of two notions, the line says `difference`; the
  confusion itself shows only in the quote.
- **Interpretive anachronism.**
- **Token vectors tested on one word.** The groups for *possible* held at the threshold, with weak structure
  (silhouette 0.103) and a weak determiner control.

## Open questions

- How to judge a trace rather than a page.
- Whether token vectors hold on a second term, and whether to precompute an occurrence collection.
- Whether a link tool helps in a dialogue, or to discover passages over the whole corpus: not tested by S9.
