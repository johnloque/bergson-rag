---
id: src-guarino2002ontoclean
type: source
title: 'Guarino and Welty 2002: OntoClean'
summary: Methodology to validate taxonomies with meta-properties (rigidity, identity, unity).
origin: external
kind: article
access: Communications of the ACM 45(2):61-65, 2002; the Handbook on Ontologies chapter, https://www.loa.istc.cnr.it/wp-content/uploads/2020/03/OverviewOntoClean-compresso.pdf
consulted_on: 2026-12-14
entities:
- brick-ontology-graph
---

Read on 2026-12-14: Guarino and Welty, "An Overview of OntoClean", Handbook on Ontologies (2004), the longer version of the 2002 CACM article, pp. 151-163.
- Rigidity: a property is rigid if essential to all its instances; anti-rigid properties (e.g. student) cannot subsume rigid ones.
- Identity criteria decide whether two entities are the same; unity criteria which parts form one whole. A property carrying an identity criterion passes it to what it subsumes, so properties with incompatible identity criteria cannot subsume each other (time duration vs time interval example).
- Worked examples: Agent is not rigid; Group is "an unstructured finite collection of wholes", extensional (+O); Social entity (-I+U+R); Organization +O+U+R; Person +O+U+R.
For us: Courant (a social grouping of thinkers whose members change) and Doctrine (a body of theses identified by its content) carry different identity criteria, so neither may subsume the other; Agent is a role, Person and Organization are the rigid types.
