---
type: registry
entity_type: stack_item
entities:
- id: stack-qdrant
  name: Qdrant server
  summary: Vector store for dense and sparse vectors; Docker image unpinned.
  status: selected
  nature: tool
  version: latest (unpinned)
- id: stack-qdrant-client
  name: qdrant-client
  summary: Python client for Qdrant.
  status: selected
  nature: library
  version: 1.19.0
  license: Apache-2.0
- id: stack-fastembed
  name: FastEmbed
  summary: BM25 sparse embedding (stemmer disabled, text arrives stemmed).
  status: selected
  nature: library
  version: 0.8.0
  license: Apache (per package metadata)
- id: stack-sentence-transformers
  name: sentence-transformers
  summary: Runs BGE-M3 and the cross-encoder reranker.
  status: selected
  nature: library
  version: 5.7.0
  license: Apache-2.0
- id: stack-bge-m3
  name: BGE-M3
  summary: BAAI multilingual dense embedding model.
  status: selected
  nature: model
  version: HF rev 5617a9f61b02
- id: stack-bge-reranker
  name: bge-reranker-v2-m3
  summary: BAAI cross-encoder reranker.
  status: selected
  nature: model
  version: HF rev 953dc6f6f85a
- id: stack-snowballstemmer
  name: snowballstemmer
  summary: French Snowball stemming for BM25.
  status: selected
  nature: library
  version: 3.1.1
  license: BSD-3-Clause
- id: stack-spacy
  name: spaCy + fr-core-news-lg
  summary: Lemmas computed at indexing (fr-core-news-lg 3.8.0) but unused by retrieval.
  status: selected
  nature: library
  version: 3.8.15
  license: MIT
- id: stack-fastapi
  name: FastAPI
  summary: HTTP API framework.
  status: selected
  nature: library
  version: 0.141.1
  license: MIT
- id: stack-sqlmodel
  name: SQLModel
  summary: ORM over SQLite for conversation persistence.
  status: selected
  nature: library
  version: 0.0.29
  license: MIT
- id: stack-react
  name: React
  summary: Frontend UI library.
  status: selected
  nature: library
  version: 19.2.8
  license: MIT
- id: stack-vite
  name: Vite
  summary: Frontend build tool.
  status: selected
  nature: tool
  version: 8.2.1
  license: MIT
- id: stack-tailwind
  name: Tailwind CSS
  summary: Frontend styling.
  status: selected
  nature: library
  version: 4.3.3
  license: MIT
- id: stack-tanstack-query
  name: TanStack Query
  summary: Frontend async state and caching.
  status: selected
  nature: library
  version: 5.101.4
  license: MIT
- id: stack-ollama
  name: Ollama
  summary: Local LLM runtime for generation and judges; retired 2026-12-02.
  status: retired
  nature: tool
  version: latest (unpinned)
- id: stack-mistral-7b
  name: Mistral 7B
  summary: Local generation and faithfulness judge model; retired.
  status: retired
  nature: model
- id: stack-mistral-nemo
  name: mistral-nemo
  summary: Local chunk judge model; retired.
  status: retired
  nature: model
- id: stack-mistral-api
  name: Mistral hosted API
  summary: Automatic fallback when the local call fails (mistral-small-latest); retired.
  status: retired
  nature: tool
- id: stack-litellm
  name: LiteLLM
  summary: Provider abstraction for LLM calls; retired with local generation.
  status: retired
  nature: library
  version: 1.97.0
  license: MIT
- id: stack-ragas
  name: RAGAS
  summary: Faithfulness and context metrics; pinned below 0.4 for an upstream import bug; retired.
  status: retired
  nature: library
  version: 0.3.9
  license: Apache (per package metadata)
- id: stack-langchain-community
  name: langchain-community
  summary: Pinned for RAGAS compatibility; retired with it.
  status: retired
  nature: library
  version: 0.3.30
- id: stack-claude-code
  name: Claude Code
  summary: Agent harness for generation and extraction through MCP; also a generation backend of the app.
  status: candidate
  nature: tool
- id: stack-mcp-python-sdk
  name: MCP Python SDK
  summary: Official SDK for the MCP server (stdio, streamable HTTP).
  status: selected
  nature: library
  version: 2.3.0
  license: MIT
- id: stack-ladybugdb
  name: LadybugDB
  summary: 'Kuzu fork: FTS, vectors and graph in one file; ranks like Qdrant, word index unsafe after
    a crash (S1).'
  status: candidate
  nature: tool
  version: 0.23.1
  license: MIT
- id: stack-ranx
  name: ranx
  summary: IR metrics of the retrieval replay; its significance test is not used.
  status: selected
  nature: library
  version: 0.3.21
  license: MIT
- id: stack-qwen3-embedding
  name: Qwen3-Embedding-0.6B
  summary: Alternative dense embedder to compare with BGE-M3 (spike S3); license unchecked.
  status: candidate
  nature: model
- id: stack-cytoscape
  name: Cytoscape.js
  summary: Candidate graph view component for the /graph screen.
  status: candidate
  nature: library
- id: stack-opencode
  name: OpenCode
  summary: Open-source agent harness and provider router (local models, cloud subscriptions, API keys);
    headless server with SDK.
  status: candidate
  nature: tool
- id: stack-gliner
  name: GLiNER
  summary: Local zero-shot span NER (bidirectional encoder) scoring spans against free-text types; rejected
    2026-12-17, spike not run.
  status: rejected
  nature: model
- id: stack-fasttext
  name: fastText French vectors
  summary: Pretrained word vectors (cc.fr.300, Common Crawl and Wikipedia), one per word, behind
    the lexical_field tool.
  status: selected
  nature: model
  version: cc.fr.300
  license: CC BY-SA 3.0
- id: stack-assistant-ui
  name: assistant-ui
  summary: React primitives for the chat shell (threads, composer, streaming, tool-call rendering); static and
    streamed threads tried with React 19 and Vite 8.
  status: selected
  nature: library
  version: 0.16.0
  license: MIT
- id: stack-assistant-stream
  name: assistant-stream
  summary: Python package emitting assistant-ui's protocols from FastAPI; state streaming and resumable streams tried.
  status: selected
  nature: library
  version: 0.0.42
  license: MIT
- id: stack-react-markdown
  name: react-markdown
  summary: Renders the Markdown of the final page of an inquiry, its quotes and references turned into buttons.
  status: selected
  nature: library
  version: 10.1.0
  license: MIT
- id: stack-interface-fonts
  name: Bricolage Grotesque and Literata
  summary: Fonts of the interface, served by the app through Fontsource; Literata for the words of Bergson and the
    final page, Bricolage Grotesque for the rest.
  status: selected
  nature: library
  version: 5.3.2 and 5.3.1
  license: OFL-1.1
---

Declared stack-items. Add entries with `.hooks/new.py entity stack_item`.
