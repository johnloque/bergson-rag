# Roadmap

T = 0 is now: this page holds only what remains to do (last updated 2026-12-25). What is done is in
`docs/components/`, the decisions and results are in `brain/`, and `brain/ROADMAP.md`, generated from the
same notes, lists every open task. Phase numbers are kept from the plan of 2026-11-30, so some are missing.

## Target

A local retrieval service that needs no LLM, the only writer of its index, exposed through MCP and HTTP: a
test bench for the retrieval engine of a personal media library. The connected agent generates and
interprets: Claude Code, or OpenCode driven by the interface.

## Now: phase 7, agent harness

Dissect v7 is the project's skill: v5, slightly preferred to v4 in a blind test, reworded so that the API no longer refuses
it, then given a complete trace. What remains, in order:

1. The display of the inquiry (p1, taken from phase 8) is built, on the page `/enquetes`, with a new look: the user's unaided reading of C09 remains.
2. Charts of the lexical tools (p2, phase 8): specificities, groups of `lexical_field`, map of the uses sorted by `sort_uses`.
3. Tool docs that keep the path to each passage and show a term's affinities across works (p2).
4. Beta data on trees, calls and satisfaction, to plan production under about 20 calls (p2).
5. Discussing an answer with the agent: the agent sorts each message, and an inquiry that changes gets a complete new version, the old one staying as it was (p2, method settled; text of the skill and trace format to show to the user first).

## Next

| Phase | What remains | Waits for | Success criterion |
|---|---|---|---|
| 6. Terms and schema | Computed Termes from salient nouns (p1); these and the expressions matched in the query and the passages returned; rule for attested lines (explicit cue and two agreeing runs) | none | No relation without a verbatim quote; attested lines found by two independent runs |
| 1. Evaluation baseline | Grade the plausible passages among the 526 unjudged of the pooled top 10 (p1, grades optional) | none | Pooled top 10 graded |
| 4. MCP server and tracing | Metrics computed on the traces, without a judge (p1); server moved onto the service of phase 3 | 3 for the move | MCP replay matches direct ranking; 100 % of calls traced |
| 3. Retrieval service | `Store` protocol, Qdrant first; search package without side effects; HTTP `/v1`; existing API delegating to it; one configuration file | none | Replay Δ = 0 ± 1 item; interface unchanged; tests green; `search` p95 under 1.5 s with reranker (4.1 s measured) |
| 5. Text retrieval | Span indexing; BM25 variant and exact phrase inside the hybrid search; embedder; reranker length cut; diversification by work; calibrated abstention; filters by section type and anthology text | 4, S2, S3 | +2 items recall@10 or +0.05 nDCG@10 on the targeted types, at most 1 item lost elsewhere; p95 in target |
| 8. Interface (low priority) | Chat on assistant-ui (streaming tried on a replayed inquiry, choice confirmed; left: the full thread, its storage and the harness behind it), one thread where the agent sorts each message; the other screens brought up to the new look; works, spans and channels; monitoring; generation through OpenCode or the user's own Claude Code, with an explicit provider choice | 4, 7, S8 | The user finds, on C09 and unaided, why a passage is there, where a query comes from and what stays uncertain; existing tests green |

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
