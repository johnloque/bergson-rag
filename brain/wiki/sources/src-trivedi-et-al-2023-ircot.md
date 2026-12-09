---
id: src-trivedi-et-al-2023-ircot
type: source
title: 'Trivedi et al. 2023: IRCoT'
summary: 'Interleave retrieval and reasoning: start from the question as typed, let what was read decide
  the next query.'
origin: external
kind: article
access: https://aclanthology.org/2023.acl-long.557
consulted_on: 2026-12-09
entities:
- brick-generation-harness
---


Read through search snippets on 2026-12-09. One-shot retrieve-and-read falls short on multi-step questions; up to +21 points of retrieval on HotpotQA, 2WikiMultihopQA, MuSiQue, IIRC. For dissect: first search with the raw question, then follow what the passages point to.
