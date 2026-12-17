# Roadmap

T = 0: 2026-12-02, the start of the agent-based redesign. The phases come from the
refactoring plan of the 2026-11-30 audit and are **proposals** under review, adjusted to the decisions taken since: an
agent generates through MCP (Claude Code directly; app users through OpenCode, with a local model or a
cloud provider, or through their own Claude Code), and the in-repo local LLM pipeline is dropped. The memory
(`brain/ROADMAP.md`, generated from `brain/wiki/registries/milestones.md`) tracks their status.

The development history before T = 0 (sprints 0 to 15) is in `docs/legacy/ROADMAP.md`, which is
not versioned any more (it stays in git history, see `git log -- docs/ROADMAP.md`). Code comments
that cite `docs/legacy/...` point to these v0 documents.

## Target

Bergson-RAG becomes the **test bench for the retrieval engine** of a personal media library:

- a local service that is the only writer of its index;
- exposure through MCP and HTTP;
- no LLM needed to run.

The connected agent does generation and interpretation: Claude Code, or OpenCode driven by the
interface. Every phase ends by replaying the question set
and comparing the result with the previous phase.

## Principles

- **Measure before changing.** Spikes live on `exp/` branches and never touch `main`. Each one produces
  a short note with a verdict and numbers.
- **One change at a time.** Each change is measured on the question set, with a few questions kept
  frozen to avoid overfitting.
- **Judge-free metrics first**: retrieval metrics and citation checks.
- **Stable ids before any ontology.**

## Phases

Effort is in focused person-days, as orders of magnitude: roughly double it for part-time work.

| # | Phase | Effort | Depends on | Success criterion |
|---|---|---|---|---|
| 0 | Feasibility spikes S1–S8 | 7–10 | — | Eight spike notes and a store decision record; S1 capped at 3 days |
| 1 | Evaluation baseline | 3–4 | S7 | At least 30 typed questions; deterministic replay in under 5 min, no network |
| 2 | Corpus as source of truth, stable ids | 4–6 | 1 | Two rebuilds give identical ids and hashes; replay Δ recall@10 = 0 ± 1 item; rebuild time measured |
| 3 | Retrieval service and `Store` interface | 4–6 | 2, S1 | Replay Δ = 0 ± 1; interface unchanged; tests green; `search` p95 under 1.5 s with reranker |
| 4 | MCP server and tracing | 3–4 | 3, S5 | Claude Code calls the tools and cites returned passage ids; MCP replay matches direct ranking; 100 % of calls traced |
| 5 | Text retrieval improvements | 4–8 | 4, S2, S3 | +2 items recall@10 or +0.05 nDCG@10 on the targeted types, at most 1 item lost elsewhere; p95 in target |
| 6 | Terms and schema for query-time extraction (no extraction over the whole corpus, 2026-12-17) | — | 2, S4 | No relation without a verbatim quote; attested lines found by two independent runs |
| 7 | Agent harness: query typology, question tree, graph built at query time (replaces the `associate` channel, 2026-12-17); started on the trial MCP server | — | — | To set with the user before the run |
| 8 | Interface enrichment and generation backends (low priority) | 6–10 | 4, 7, S8 | A batch of 20 reviewed in 10 min or less; 200-node subgraph in under 1 s; existing tests green |
| 9 | In-repo LLM pipeline removal and cleanup | 2–3 | 4 | `uv sync` pulls no ragas, langchain or litellm; CI faster; replay unchanged |

### Phase 0: spikes

| Spike | Question |
|---|---|
| S1 | Store: does LadybugDB cover French full-text search, exact filtered vector search and PPR? Otherwise keep Qdrant behind `Store`. **Done** (2026-12-08): search yes, crash safety and PPR on macOS no. Qdrant stays |
| S2 | BM25 for French: Snowball stems, spaCy lemmas or raw tokens; exact phrase search |
| S3 | Why does BGE-M3 miss framed queries? Short spans, query without framing words, Qwen3-Embedding |
| S4 | Relation extraction by the agent: valid JSON, auto-acceptance rate, precision, polarity traps |
| S5 | MCP Python SDK over stdio with Claude Code and a second client. **Passed with Claude Code** (2026-12-07); OpenCode moved to S8 |
| S6 | Personalized PageRank over a minimal graph built without an LLM. **Not run**: PageRank dropped (2026-12-17) |
| S7 | Evaluation tooling: ranx against an in-house script; Phoenix or promptfoo tried briefly |
| S8 | OpenCode headless and `claude -p` with the MCP server: one local model and one cloud provider; correct tool calls, cited ids, latency, permissions limited to the MCP tools. The local model waits for hardware |
| S9 | After S4, outside phase 0: does an agent writing structured graph queries bring better passages and links than search alone, on three research subjects? **Done** (2026-12-17): no gain over search alone; no larger extraction, graph built at query time |
| S10 | Outside phase 0: do fastText neighbours give usable semantic fields, from an image and from a concept? |

### Phase details

- **1. Evaluation baseline.**
  - Done: `eval/questions.yaml` with 40 typed questions, replay script and baseline.
  - Remaining: pool the top 10 of `bm25`, `dense`, `rrf` and `rrf+rerank`, then grade it.
- **2. Corpus as source of truth.**
  - Pinned corpus and content-addressed sources.
  - Markdown/YAML export.
  - `passage_id` + `content_sha` + `id_history`, with the old ids kept as `legacy_ids`.
  - Fixed edition metadata; heading-only paragraphs filtered out.
  - `make index` builds everything from these files.
- **3. Retrieval service.**
  - A `Store` protocol (Qdrant first).
  - A side-effect-free `search` returning whole passages up to 800 words; `read_span`, `neighbors`.
  - `/v1` HTTP API; the existing API delegates to the service.
  - Configuration centralised in one file.
- **4. MCP server.** From the S5 trial server: tools `search`, `read_span`, `neighbors`, `list_works`, plus `tool_calls` tracing
  and an evaluation replay through the MCP client.
- **5. Text retrieval improvements.**
  - Span indexing, the chosen BM25 variant plus exact phrase search, the chosen embedder.
  - Reranker length cut, diversification by work, calibrated abstention.
  - Filters by section type and anthology text.
- **6. Terms and schema.** Relations are extracted only at query time (2026-12-17); no extraction over
  the whole corpus.
  - Schema v2 definitions, computed Termes (salient nouns), rule for attested lines.
  - Multi-word terms (POS patterns, G2, C-value), each linked to its head word and its modifier by a computed
    relation that shares a form, not a meaning.
- **7. Agent harness** (replaces the graph channel, 2026-12-17; in progress, on the trial MCP server without
  waiting for phases 3 and 4). A typology of queries to choose the tools;
  a question tree tied to the user's question; a graph built for each question as the trace of the agent's
  reasoning, without PageRank; lexical fields from an image and from a concept (S10) and co-occurrence with
  specificity as tools for the agent.
- **8. Interface.** `GET /works`, display of spans and channels, `/graph`, `/review`, `/monitoring`,
  generation through two backends, OpenCode and the user's own Claude Code (the latter enabled for
  distribution only once Anthropic approves): explicit provider choice shown in the UI, no silent
  fallback, streaming, citations checked without a judge.
- **9. Cleanup.**
  - Remove the in-repo local generation (Ollama via LiteLLM), the chunk judge and the hosted Mistral
    fallback (already decided). Local models remain available through OpenCode.
  - Archive the judge calibration tooling.
  - Drop RAGAS, LangChain and LiteLLM.

## Open questions that shape the plan

- Corpus redistribution license (UQAC terms).
- Reference edition for page citations.
- Validation of the ontology schema.
- Review budget.
- Value of an independent judge next to the agent.
- Which local model runs the tool loop acceptably (spike S8), and validation of the providers offered
  through OpenCode (`docs/components/generation.md`).
- Media library scope.

They are tracked in `brain/` as question notes.

## Cross-cutting risks

1. **Unstable ids**: phase 2 must come before any ontology.
2. **Annotation and review time**: this is the main bottleneck.
3. **Text and pagination from different editions**: page citations may be wrong for some works; check
   a sample in phase 2.
4. **Documentation debt**: keep docstrings factual and decisions short (in `brain/`).
