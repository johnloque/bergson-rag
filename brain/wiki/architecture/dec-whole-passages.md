---
id: dec-whole-passages
type: decision
title: Return whole passages up to 800 words
summary: search returns a passage whole up to 800 words (97% of the corpus), then its beginning marked truncated;
  read_span gives the rest.
status: active
created: 2026-12-07
updated: 2026-12-07
verified: partial
entities:
- brick-mcp-server
- brick-retrieval-service
- concept-citable-span
sources:
- src-user-direction-on-spike-s5-and-the-mcp-tools
- src-spike-s5-measurements
decided_on: 2026-12-07
verified_on: 2026-12-07
supersedes:
- dec-citable-spans
justified_by:
- src-spike-s5-measurements
- src-user-direction-on-spike-s5-and-the-mcp-tools
rejected_options:
- excerpts of 80 words at most
- window sharing the most words with the question
- window chosen by the reranker
---

The audit plan asked for excerpts of 80 words at most. Bergson's argument often runs over a whole paragraph, so an excerpt risks missing the key sentence or a quote out of context. Whole passages cost more text: in five searches of the trial, 1,700 to 3,800 words instead of 400 to 640.

Beyond the limit, choosing the window brings nothing measurable. Key sentence kept, out of 54 passages over 400 words:
- 400 words: beginning 39, window sharing the most word stems with the question 37, window chosen by the reranker 41 (about 0.8 s more per passage);
- 600 words: beginning 45; 800 words: beginning 50, word stems 50.

Indicative only: one sentence per passage, picked by the agent and not reviewed.

To revisit: shorter results for a local model with a small context (q-local-model-tool-loop). Indexing short spans while returning the parent passage is another matter, still planned for phase 5.
