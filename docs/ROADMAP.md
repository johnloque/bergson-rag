# Roadmap

T = 0 is now: this page holds only what remains to do (last updated 2026-12-18). What is done is in
`docs/components/`, the decisions and results are in `brain/`, and `brain/ROADMAP.md`, generated from the
same notes, lists every open task. Phase numbers are kept from the plan of 2026-11-30, so some are missing.

## Target

A local retrieval service that needs no LLM, the only writer of its index, exposed through MCP and HTTP: a
test bench for the retrieval engine of a personal media library. The connected agent generates and
interprets: Claude Code, or OpenCode driven by the interface.

## Now: phase 7, agent harness

The query typology, the trace and the reasoning loop (dissect v4) are in place. On a first question, C01,
search alone missed three useful passages, so the other tools come first. In order:

1. **Serve the other tools over MCP** (p1), separate ones that the agent chooses by need (`uses_by_work` is served):
   - `cooccurrence`, next: the words a term is significantly associated with, and in which sub-corpus;
   - then the **inventory of expressions** (p1, from phase 6), built at ingestion: noun and adjective patterns, G2,
     C-value, each expression linked to its head and modifier; the user glances at the first 50;
   - `lexical_field`: the words akin to a term, or the fields that form around a concept;
   - `sort_uses`: the different types of use of a term, with an optional correction by form; the agent judges whether
     the groups are clear.

   An expression such as *élan vital* counts as one term. The tools return leads, quotable only once read. Along with them: several queries per `search`, no repeated text
   for a passage already returned, one HTTP server kept running.
2. **Rerun C01** with these tools: does the agent open the works it had left out (*Les Deux Sources*
   first), and do the missed passages come back? This is also the first real run of two
   rules: one sub-question per work where the notion appears, and every returned passage used or set aside
   with a reason.
3. **Compare with dissect v3** (p1) on a few complex questions, rule written before the run, trace and
   answer judged blind by the user.
4. **Then** (p2): words around a concept grouped into fields, as a tool; tool docs that keep the path to each
   passage and show a term's affinities across works; beta data on trees, calls and satisfaction, to plan
   production under about 20 calls.

Success criterion: to set with the user before the comparison.

## Next

| Phase | What remains | Waits for | Success criterion |
|---|---|---|---|
| 6. Terms and schema | Computed Termes from salient nouns (p1); multi-word terms (p1, done within phase 7); rule for attested lines (explicit cue and two agreeing runs) | none | No relation without a verbatim quote; attested lines found by two independent runs |
| 1. Evaluation baseline | Grade the plausible passages among the 526 unjudged of the pooled top 10 (p1, grades optional) | none | Pooled top 10 graded |
| 4. MCP server and tracing | Metrics computed on the traces, without a judge (p1); server moved onto the service of phase 3 | 3 for the move | MCP replay matches direct ranking; 100 % of calls traced |
| 3. Retrieval service | `Store` protocol, Qdrant first; search package without side effects; HTTP `/v1`; existing API delegating to it; one configuration file | none | Replay Δ = 0 ± 1 item; interface unchanged; tests green; `search` p95 under 1.5 s with reranker (4.1 s measured) |
| 5. Text retrieval | Span indexing; BM25 variant and exact phrase inside the hybrid search; embedder; reranker length cut; diversification by work; calibrated abstention; filters by section type and anthology text | 4, S2, S3 | +2 items recall@10 or +0.05 nDCG@10 on the targeted types, at most 1 item lost elsewhere; p95 in target |
| 8. Interface (low priority) | Graphical display of the traces; works, spans and channels; monitoring; generation through OpenCode or the user's own Claude Code, with an explicit provider choice | 4, 7, S8 | The graphical display of the traces succeeds (how to judge it: to set with the user); existing tests green |

Outside the phases (p2): one configuration per corpus (language, linguistic tools, segmentation, references).

## Spikes left

| Spike | Question |
|---|---|
| S2 | BM25 for French inside the hybrid search: Snowball stems, spaCy lemmas or raw tokens; exact phrase search |
| S3 | Why does BGE-M3 miss framed queries? Short spans, query without framing words, Qwen3-Embedding. Its success criterion is already met: raise it first, or drop the spike |
| S8 | OpenCode headless and `claude -p` with the MCP server: tool calls, cited ids, latency, permissions. The local model waits for hardware |

## Open questions

- Corpus redistribution license (UQAC terms); until then, no whole passage is committed.
- Reference edition for page citations: text and page numbers come from different editions.
- Which machine, and which local model runs the tool loop acceptably; providers offered through OpenCode.
- Can the app run the user's own Claude Code?
- Value of an independent judge next to the agent.
- Scope of the media library.

## Principles

- **Measure before changing.** Spikes live on `exp/` branches and end with a short note: verdict and numbers.
- **One change at a time**, measured on the question set, with a few questions kept frozen.
- **Judge-free metrics first**: retrieval metrics and citation checks.
- **The user's reading time is the bottleneck**: a few short judgments, no line-by-line review.
