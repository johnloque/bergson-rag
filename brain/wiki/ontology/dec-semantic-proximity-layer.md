---
id: dec-semantic-proximity-layer
type: decision
title: Proximity and distinction layer for graph traversal
summary: Concept kinship (apparente_a), ordinary-language term proximity (proche_de) and typed antagonism paths let traversal escape rigid terminology.
status: active
created: &id001 2026-12-03
updated: 2026-12-04
verified: unchecked
entities:
- brick-ontology-graph
- stack-bge-m3
- concept-attested-relation
- concept-ppr
- brick-mcp-server
justified_by:
- exp-bge-m3-token-vectors-probe
sources:
- src-user-direction-2026-12-03
- src-user-direction-2026-12-04
- src-audit-02-ontology-proposal
decided_on: *id001
rejected_options:
- term-to-term synonym edges standing for conceptual equivalence (false transitivity)
- static word embeddings trained on the corpus (about 593k words, multiword terms)
- embedding proximity alone (it puts opposites such as duration and space close together)
- attention weights as term profiles or as explanations (fragile, head-dependent)
- explicit sense inventories or clustering of occurrences into senses
---

Amends dec-ontology-v1 (proposed); details follow its validation (q-ontology-schema-validation).

- Equivalence: two terms expressing the same concept (`exprime`), extracted by the agent on explicit cues ("c'est-à-dire", "ce que nous appelions"), sense decided per passage.
- `apparente_a` (concept to concept): attested when extracted with a cue, otherwise suggested from LLM-free candidates (occurrence-level BGE-M3 similarity plus co-occurrence), sampled for review; suggested edges guide traversal only. Since 2026-12-04 comparisons are made occurrence by occurrence, not between mean profiles: each term keeps its occurrence vectors (last-layer per-token vectors or ColBERT head, averaged over sub-words, centred on the corpus mean; exp-bge-m3-token-vectors-probe), so senses are handled by context without a sense inventory; kinship between two concepts is the mean of their k closest occurrence pairs. The mean profile stays a comparison variant in spike S6. A suggestion is explained by its closest occurrence pairs and shared co-occurring words, shown as text; attention weights are not used.
- `proche_de` (term to term): ordinary-language proximity, for linking the user's wording to Bergson's terms; low weight, never evidence, never applied to an occurrence used in a technical sense. Seeded from a gloss and everyday paraphrases written by the agent per term during extraction, and from query-time matching: BGE-M3 is pretrained on general text, so per-token vectors of the query land in the same space as term occurrences and give entry points directly. A French lexical resource is a last resort, added only if measurements show gaps; its remaining value is typed relations and a citable reason (q-lexical-resource-license).
- Antagonism, two typed relations, both traversed and labelled as contrast, so a notion can be defined by what it is opposed to: distinctions (`pole_de`, a difference of nature between two poles) and `s_oppose_a` (concept to concept, contrary, attested only). Bergson against a rejected doctrine stays the existing `critique` relation, also traversed as contrast. Embedding candidates exclude antagonistic pairs.
- Queries are linked before traversal: `lookup_terms` matches the query's token vectors against term occurrences (best matches, MaxSim-style, weighted by occurrence date when a period is given) and the query against each term's label, gloss and paraphrases, and an MCP `lookup_terms` tool lets the agent restate the question in Bergson's vocabulary. Measured in spikes S4 and S6 and on terminological questions.
