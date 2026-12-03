# Bergson-RAG

Bergson-RAG is a retrieval engine over the complete works of the philosopher Henri Bergson (8 works,
1888–1934, in French). It is being redesigned into a **local, LLM-free retrieval service exposed to an
agent through MCP**. The agent reads the passages, generates the answers and cites them: Claude Code
directly, or the web interface, which drives OpenCode (local model or cloud provider) or the user's own
Claude Code. The project is also the test bench for the retrieval engine of a future personal media
library.

## Status

🚧 **Redesign starting (T = 0, 2026-12-02).** The code is still the v0 local chatbot:

- hybrid retrieval and reranking;
- generation by a local Mistral model through Ollama;
- a React interface.

The new direction is set:

- generation and interpretation move to the agent (Claude Code, or OpenCode for app users);
- the in-repo local LLM pipeline is dropped; local models remain an option through OpenCode;
- the service becomes retrieval-only and gets an MCP server;
- a passage-anchored ontology adds a graph channel.

The phases are in [`docs/ROADMAP.md`](docs/ROADMAP.md). Nothing of the new architecture is implemented
yet.

## What works today

- **Hybrid retrieval.**
  - BM25 on French Snowball stems plus BGE-M3 dense vectors, fused by RRF in Qdrant.
  - Reranking by `bge-reranker-v2-m3`.
  - Filters by work and by date.
- **Page-accurate passages.** One passage per paragraph, with page references (including unnumbered
  pages) resolved from the TEI encoding.
- **Interface.** A React UI to search, inspect, curate passages and read their neighbors, with
  conversation history.
- **Local generation** (Ollama + Mistral) and its LLM judges. **Being removed**: the code automatically
  falls back to the hosted Mistral API when the local call fails, which breaks the local-only goal.

## Known limitations

- **Unstable ids.** Paragraph and chunk ids are sequential, so any corpus correction shifts them.
  Stable ids come first in the plan.
- **Small question set.** 12 questions only (target: 40, of varied types); every measured figure so
  far is exploratory.
- **No standalone search.** Retrieval is coupled to conversation persistence; there is no MCP server
  yet.
- **Editions.** The text comes from UQAC reprints while page numbers follow Gallica facsimiles; not yet
  checked against the facsimiles.
- **Unsupported questions.** Questions that span several works or concern relations between concepts
  are not well served yet; the graph channel targets them.

Details per component: [`docs/components/`](docs/components/).

## Running the current v0

Requires Docker, `uv` and `git`. `make quickstart` does the following:

1. fetches the corpus;
2. builds the index;
3. sets up native Ollama and the native ML service;
4. starts the stack: frontend at `http://localhost:3000`, API at `http://localhost:8000`.

The Ollama steps will disappear with the in-repo generation.

## Stack

| Layer | Today | Target |
|---|---|---|
| Store | Qdrant (dense + sparse) | Qdrant behind a `Store` interface (LadybugDB evaluated in a spike) |
| Embeddings, reranking | BGE-M3, bge-reranker-v2-m3 (sentence-transformers), FastEmbed BM25, Snowball | Same, revisited by measured spikes |
| Service | FastAPI + SQLite (SQLModel) | Retrieval package, `/v1` HTTP API, MCP server, SQLite traces |
| Generation | Ollama + Mistral (LiteLLM), RAGAS judge | The connected agent: Claude Code via MCP, or the UI driving OpenCode (local or cloud) or the user's Claude Code |
| Evaluation | recall@k / MRR on 12 questions, RAGAS | 40 typed questions, nDCG, citation checks without a judge, ranx |
| Interface | React 19, Vite, Tailwind 4, TanStack Query | Same, plus OpenCode generation, graph, review and monitoring screens (low priority) |

## Documentation

- [`docs/README.md`](docs/README.md): map of the documentation.
- [`brain/`](brain/): the project memory (decisions, experiments, limitations, open questions). Start
  with `brain/HOT.md` and `brain/PROJECT.md`.

## License

The code is under the MIT license (see [`LICENSE`](LICENSE)).

Bergson died in January 1941, so his works have been in the public domain in France since 2012. The
digital text comes from the UQAC "Classiques des sciences sociales", whose terms of use have not been
checked yet. Redistributing the derived corpus therefore waits for that check. This is not legal
advice.

## Contributing

PR workflow even in solo development: see [`CONTRIBUTING.md`](CONTRIBUTING.md).
