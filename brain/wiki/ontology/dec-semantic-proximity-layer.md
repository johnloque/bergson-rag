---
id: dec-semantic-proximity-layer
type: decision
title: Proximity and distinction layer for graph traversal
summary: Concept kinship (apparente_a), ordinary-language term proximity (proche_de) and typed antagonism paths let traversal escape rigid terminology.
status: active
created: &id001 2026-12-03
updated: 2026-12-16
verified: unchecked
entities:
- brick-ontology-graph
- stack-bge-m3
- stack-fasttext
- concept-attested-relation
- concept-ppr
- brick-mcp-server
justified_by:
- exp-bge-m3-token-vectors-probe
sources:
- src-user-direction-2026-12-03
- src-user-direction-2026-12-04
- src-audit-02-ontology-proposal
- src-user-direction-on-lexical-kinship
- src-grave2018fasttext
decided_on: *id001
rejected_options:
- term-to-term synonym edges standing for conceptual equivalence (false transitivity)
- static word embeddings trained on the corpus (about 593k words, multiword terms)
- embedding proximity alone (it puts opposites such as duration and space close together)
- attention weights as term profiles or as explanations (fragile, head-dependent)
- explicit sense inventories or clustering of occurrences into senses
- dictionary links, word clusters and a literal or figurative status per occurrence (too intricate)
- a table of word positions (the lemma files keep the order)
---

Amends dec-ontology-v1 (proposed); details follow its validation (q-ontology-schema-validation).

- Equivalence: two terms expressing the same concept (`exprime`), extracted by the agent on explicit cues ("c'est-à-dire", "ce que nous appelions"), sense decided per passage.
- `apparente_a` (concept to concept): attested when extracted with a cue, otherwise suggested from LLM-free candidates (occurrence-level BGE-M3 similarity plus co-occurrence), sampled for review; suggested edges guide traversal only. Since 2026-12-04 comparisons are made occurrence by occurrence, not between mean profiles: each term keeps its occurrence vectors (last-layer per-token vectors or ColBERT head, averaged over sub-words, centred on the corpus mean; exp-bge-m3-token-vectors-probe), so senses are handled by context without a sense inventory; kinship between two concepts is the mean of their k closest occurrence pairs. The mean profile stays a comparison variant in spike S6. A suggestion is explained by its closest occurrence pairs and shared co-occurring words, shown as text; attention weights are not used.
- `proche_de` (term to term): ordinary-language proximity, for linking the user's wording to Bergson's terms; low weight, never evidence, no review. Since 2026-12-08 the links are the nearest neighbours of each lemma in pretrained fastText vectors (stack-fasttext), the same in every passage: occurrences are not checked one by one, so a word used in another sense stays linked. This replaces the glosses and paraphrases of the agent as the main seed. BGE-M3 token vectors of the query still give entry points.
- Antagonism, two typed relations, both traversed and labelled as contrast, so a notion can be defined by what it is opposed to: distinctions (`pole_de`, a difference of nature between two poles) and `s_oppose_a` (concept to concept, contrary, attested only). Bergson against a rejected doctrine stays the existing `critique` relation, also traversed as contrast. Embedding candidates exclude antagonistic pairs.
- Queries are linked before traversal by `lookup_terms` (revised 2026-12-09, aligned with dec-ppr-propagation and dec-vector-roles):
  - a word of the question that is a corpus term is matched by its ColBERT vector in the question against the term's occurrences in Bergson's sense (best matches, MaxSim-style, weighted by occurrence date when a period is given); the question's sentence vector is never compared with occurrence vectors;
  - a word absent from the corpus is matched through its fastText neighbours among corpus lemmas, with a low weight; the agent sees them and removes off-topic ones;
  - the words of the question are also matched against each term's label, gloss and paraphrases.

  The matches are the term entry points of `s` in the propagation, next to the passages closest by the dense vector. An MCP `lookup_terms` tool shows them to the agent, which can restate the question in Bergson's vocabulary. They never expand the normal search. Measured in spikes S4 and S6 and on terminological questions.

2026-12-16 (dec-ontology-v2-terms-and-affinity): `exprime`, `apparente_a`, `pole_de` and `s_oppose_a` become one relation, `affinite`, with a mode; kinship suggested by vectors stays a suggested `affinite` in mode parente. Difference and opposition are never suggested.

2026-12-16, third case of `lookup_terms`, agreed by the user: a word present in the corpus but no Terme (« outil », 15 passages). The tool returns both its own passages, found by word search, and its nearest fastText neighbours among the Termes, with a low weight, for the agent to prune. Over the salient nouns, « outil » gives instrument first (0.62), then système (0.52); « accoutumance » gives illusion and excitation (0.45) before habitude (0.42), so the neighbours cannot be followed blindly.

2026-12-18: `lookup_terms` is absorbed by `lexical_field` from a term (dec-separate-harness-tools).
