---
id: src-gutierrez2024hipporag
type: source
title: 'Gutiérrez et al. 2024: HippoRAG'
summary: KG plus Personalized PageRank from query entities as long-term memory for multi-hop retrieval.
origin: external
kind: article
access: https://arxiv.org/abs/2405.14831 (NeurIPS 2024)
consulted_on: 2026-12-04
entities:
- brick-graph-channel
- concept-ppr
---

Read on 2026-12-04 (abstract and HTML full text; later sections through a model summary, numbers to check in the PDF). Schemaless OpenIE graph, synonymy edges (cosine > 0.8), PPR from query nodes (damping 0.5); 2Wiki R@5 68.2 to 89.1, HotpotQA slightly lower; neighbours without PPR worse than query nodes alone; REBEL extraction collapses results. HippoRAG 2 (arXiv 2502.14802, ICML 2025) adds passage nodes (about +6 R@5) and query-to-triple seeding. For us: passage nodes in the PPR graph, node specificity, extraction recall matters. Checked in the PDF on 2026-12-08: damping 0.5 is the probability of restarting from the query nodes, tuned on 100 MuSiQue examples; performance is "rather robust" to it.
