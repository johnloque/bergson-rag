# Bergson-RAG

Bergson-RAG is a retrieval engine over the complete works of the philosopher Henri Bergson (8 works,
1888–1934, in French). It is being redesigned into a **local, LLM-free retrieval service exposed to an
agent through MCP**. The agent reads the passages, generates the answers and cites them: Claude Code
directly, or the web interface, which drives OpenCode (local model or cloud provider) or the user's own
Claude Code. The project is also the test bench for the retrieval engine of a future personal media
library.

## Status

🚧 **Redesign starting (T = 0, 2026-12-02).** The code is the v0 retrieval stack, without its local
LLM pipeline (removed on 2026-12-04):

- hybrid retrieval and reranking;
- a React interface to search and curate passages.

The new direction is set:

- generation and interpretation move to the agent (Claude Code, or OpenCode for app users);
- the repository holds no LLM code; local models remain an option through OpenCode;
- the service becomes retrieval-only and gets an MCP server;
- the agent builds, for each question, a passage-anchored graph that traces its reasoning.

The phases are in [`docs/ROADMAP.md`](docs/ROADMAP.md). A trial MCP server is
the first piece of the new architecture.

## What works today

- **Hybrid retrieval.**
  - BM25 on French Snowball stems plus BGE-M3 dense vectors, fused by RRF in Qdrant.
  - Reranking by `bge-reranker-v2-m3`.
  - Filters by work and by date.
- **Page-accurate passages.** One passage per paragraph, with page references (including unnumbered
  pages) resolved from the TEI encoding.
- **Interface.** A React UI to search, inspect, curate passages and read their neighbors, with
  conversation history. A chat page replays a recorded inquiry; no agent answers in it yet.
- **Citation checks.** Deterministic checks of cited ids, fabricated titles and title/year mismatches
  (`src/generation/guardrail.py`), kept to check an agent's answers.

- **Trial MCP server.** Claude Code can search the works, read passages and cite them; see
  [`docs/components/architecture.md`](docs/components/architecture.md#mcp-trial-server).

## Known limitations

- **Unstable ids.** Paragraph and chunk ids are sequential, so any corpus correction shifts them.
  Stable ids come first in the plan.
- **Small question set.** 40 typed questions, not all retrieved passages judged yet: the differences
  measured between configurations remain provisional.
- **No standalone HTTP search.** The API creates a conversation turn for every search; only the MCP trial
  server searches without storing anything.
- **Editions.** The text comes from UQAC reprints while page numbers follow Gallica facsimiles; not yet
  checked against the facsimiles.
- **Unsupported questions.** Questions that span several works or concern relations between concepts
  are not well served yet; the agent harness of phase 7 targets them.

Details per component: [`docs/components/`](docs/components/).

## Running the current v0

Requires Docker, `uv` and `git`. `make quickstart` does the following:

1. fetches the corpus;
2. builds the index;
3. sets up the native ML service;
4. starts the stack: frontend at `http://localhost:3000`, API at `http://localhost:8000`.

## Stack

| Layer | Today | Target |
|---|---|---|
| Store | Qdrant (dense + sparse) | Qdrant behind a `Store` interface (LadybugDB evaluated in spike S1, not adopted) |
| Embeddings, reranking | BGE-M3, bge-reranker-v2-m3 (sentence-transformers), FastEmbed BM25, Snowball | Same, revisited by measured spikes |
| Service | FastAPI + SQLite (SQLModel), trial MCP server | Retrieval package, `/v1` HTTP API, MCP server, SQLite traces |
| Generation | None in the repository | The connected agent: Claude Code via MCP, or the UI driving OpenCode (local or cloud) or the user's Claude Code |
| Evaluation | 40 typed questions, recall@k, nDCG, MRR with intervals (ranx, scipy) | Pooled judgments, citation checks without a judge |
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
