# Roadmap

T = 0 is now: this page holds only what remains to do (last updated 2026-12-27). What is done is in
`docs/components/`, the decisions and results are in `brain/`, and `brain/ROADMAP.md`, generated from the
same notes, lists every open task. Phase numbers are kept from the plan of 2026-11-30, so some are missing.

## Target

A local retrieval service that needs no LLM, the only writer of its index, exposed through MCP and HTTP: a
test bench for the retrieval engine of a personal media library. The connected agent generates and
interprets: Claude Code, or OpenCode driven by the interface.

## Now: phase 7, agent harness

Dissect v8 is the project's skill: v5, slightly preferred to v4 in a blind test, reworded so that the API no longer refuses
it, then given a complete trace, then made to say what each sub-question starts from (answers slightly preferred in a blind test, questions hardly changed). Setting two readings against each other in a hypothesis, then announcing what each answer decides, were tried and not kept: some questions still follow loosely, which is accepted for now. The chat, with the user's Claude Code behind it, was tried on real conversations on
2026-12-26 and accepted. What remains, in the order agreed with the user:

1. The journal of the calls, folded under the question tree (p1).
2. First publication (p1): the code, for each person to install at home with their own Claude Code. Terms to read again, installation tried from a fresh copy, README rewritten, two or three first readers.
3. Charts of the lexical tools (p2).
4. Discussing an answer with the agent: an inquiry that changes gets a complete new version, the old one staying as it was (p2, method settled).
5. Tool docs that keep the path to each passage and show a term's affinities across works (p2).
6. Beta data on trees, calls and satisfaction, to plan production under about 20 calls (p2).

## Next

| Phase | What remains | Waits for | Success criterion |
|---|---|---|---|
| 6. Terms and schema (not a priority) | Computed Termes from salient nouns (p2); these and the expressions matched in the query and the passages returned | none | No relation without a verbatim quote |
| 4. MCP server and tracing | Metrics computed on the traces, without a judge (p1); server moved onto the service of phase 3 | 3 for the move | MCP replay matches direct ranking; 100 % of calls traced |
| 3. Retrieval service | `Store` protocol, Qdrant first; search package without side effects; HTTP `/v1`; MCP server delegating to it; one configuration file | none | Replay Δ = 0 ± 1 item; interface unchanged; tests green; `search` p95 under 1.5 s with reranker (4.1 s measured) |
| 5. Text retrieval | Span indexing; BM25 variant and exact phrase inside the hybrid search; embedder; reranker length cut; diversification by work; calibrated abstention; filters by section type and anthology text | 4, S2, S3 | +2 items recall@10 or +0.05 nDCG@10 on the targeted types, at most 1 item lost elsewhere; p95 in target |
| 8. Interface (low priority) | Chat on assistant-ui: sorting of the remarks on an inquiry, new versions of an inquiry; works, spans and channels; monitoring; generation through OpenCode next to the user's own Claude Code, with an explicit provider choice | 4, 7, S8 | The user finds, on C09 and unaided, why a passage is there, where a query comes from and what stays uncertain; existing tests green |

Outside the phases (p2): one configuration per corpus (language, linguistic tools, segmentation, references).

## Spikes left

| Spike | Question |
|---|---|
| S2 | BM25 for French inside the hybrid search: Snowball stems, spaCy lemmas or raw tokens; exact phrase search |
| S3 | Why does BGE-M3 miss framed queries? Short spans, query without framing words, Qwen3-Embedding. Its success criterion is already met: raise it first, or drop the spike |
| S8 | OpenCode headless with the MCP server (`claude -p` is in place): tool calls, cited ids, latency, permissions. The local model waits for hardware |

## Open questions

- Reference edition for page citations: text and page numbers come from different editions.
- Which machine, and which local model runs the tool loop acceptably; providers offered through OpenCode.
- May a distributed app run each user's own Claude Code? In place for the owner's use; Anthropic's approval to ask for.
- Value of an independent judge next to the agent.
- Scope of the media library.

## Principles

- **Measure before changing.** Spikes live on `exp/` branches and end with a short note: verdict and numbers.
- **One change at a time**, measured on the question set, with a few questions kept frozen.
- **Judge-free metrics first**: retrieval metrics and citation checks.
- **The user's reading time is the bottleneck**: a few short judgments, no line-by-line review.
