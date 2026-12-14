---
id: src-chesnevar2006aif
type: source
title: 'Chesñevar et al. 2006: Argument Interchange Format'
summary: AIF, a shared ontology for representing arguments.
origin: external
kind: article
access: The Knowledge Engineering Review 21(4):293-316, 2006; PDF at http://jmvidal.cse.sc.edu/library/chesnevar06a.pdf
consulted_on: 2026-12-14
entities:
- brick-ontology-graph
---

Read on 2026-12-14, sections 1-3.5 of the KER PDF (24 pages).
- Two node kinds: I-nodes (claims, domain content) and S-nodes, applications of schemes: inference (RA), conflict (CA), preference (PA) (§3.2.2).
- "I-to-I edges are forbidden, because I-nodes cannot be connected without an explanation for why that connection is being made" (§3.2.4): every link between claims goes through a scheme node.
- The authors do not define "argument" itself (§3.1). Rebut, undercut, attack and defeat are derived concepts for an extension ontology (§3.2.5).
- Context (§3.5) names participants, the dialogue topic ("the question under enquiry") and background theory.
For us: Thesis = I-node, Argument = RA application, objection = CA application; a direct thesis-to-thesis `implique` is an I-to-I edge.
