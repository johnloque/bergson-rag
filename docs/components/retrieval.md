# Retrieval

Status as of 2026-12-28. Derived from `brain/wiki/retrieval/`; the memory is the source of truth.

## In place

- **Sparse channel.** BM25 on French Snowball stems, with an IDF modifier in Qdrant (`src/indexing/`).
- **Dense channel.** BGE-M3 embeddings (`src/indexing/embeddings.py`).
- **Fusion.** RRF with k = 1, computed in Qdrant over 50 candidates per channel, with a deterministic
  `chunk_id` tie-break (`src/retrieval/hybrid.py`).
- **Filters** by work and by date (`src/retrieval/filtering.py`):
  - publication mode: a native Qdrant filter;
  - anthology-text mode: applied after retrieval, on an over-fetched candidate set.
- **Reranking.** `bge-reranker-v2-m3` rescores 15 candidates (`src/retrieval/reranking.py`), one pair at a
  time by default; `RERANK_BATCH_SIZE` changes the batch size.
- **Query** used as typed: no reformulation, no expansion.
- **One atomic tool** (decided on 2026-12-17). The agent searches only through this hybrid, reranked search;
  there is no BM25-only tool. Other agent tools give words or sentences, not a second search engine.
- **Models** run in the process of the MCP server. Hugging Face
  revisions are pinned in `pyproject.toml`.
- **Measured first (August 2026, exploratory, n = 10; reference figures on 40 questions in
  [`evaluation.md`](evaluation.md)).** k = 1 was chosen on these 10 questions and not swept again since.
  - The dense and sparse channels complement each other.
  - Reranking lifts recall@1 from 0.40 to 0.90 and MRR from 0.61 to 0.90.
  - Q009 is still not found.

## Known limitations

- **The dense channel misses some "framed" queries**: Q003 is not in its top 50 (BM25 ranks it 1st) and
  Q009 is 39th. Q001 and Q004, missed in August, are now 3rd and 1st. Three hypotheses:
  - dilution in long paragraphs;
  - framing noise ("Bergson", "thèse", "image");
  - truncation by the encoder.
- **Long paragraphs.**
  - 440 chunks exceed 400 words (maximum 2,279).
  - Hybrid search with reranking takes 2.6 s (p50) to 4.1 s (p95) natively on 40
    questions, down from 6–8 s (p50) with batches of 32.
  - No `max_length` is passed to the cross-encoder.
- **Hand-set confidence thresholds.** Read as abstention, the lowest tier (best rerank score under 0.28)
  flags the 4 unanswerable questions but also 5 of 36 answerable ones.
- **No exact phrase search, no lemma search, no diversification by work, no abstention.**

## To implement

- **Spikes.**
  - S1 (done 2026-12-08): LadybugDB 0.23.1 ranks as well as Qdrant (hybrid recall@10 0.972 for both), filters
    without loss and builds in 8 s from stored vectors. But after a crash its word index silently misses the latest
    rows, and its PageRank extension does not load on macOS arm64. Qdrant stays, behind a `Store` interface;
    LadybugDB is only a candidate for structured graph queries (S9, see `ontology.md`). Rerun with
    `uv run --group eval --with ladybug==0.23.1 python -m eval.scripts.compare_stores`.
  - S2: BM25 tokenisation (stems, lemmas or raw tokens) and exact phrase search; since 2026-12-17 it only tunes
    the BM25 channel inside the hybrid, under phase 5, with no urgency.
  - S3: dense variants (short spans, query without framing words, Qwen3-Embedding).
- **Phase 3.**
  - A `Store` protocol with Qdrant as reference implementation.
  - A side-effect-free `search` returning whole passages up to 800 words (passage id, offsets, page,
    channels, scores). The MCP trial server already sizes its results this way (see `architecture.md`).
  - `read_span` and `neighbors`.
  - Target: p95 under 1.5 s with the reranker.
- **Phase 5.** One change at a time, each measured:
  1. indexing of short spans, still returning the parent paragraph;
  2. the BM25 variant chosen in S2, plus exact phrase search;
  3. the embedder chosen in S3;
  4. a reranker length cut;
  5. diversification by work;
  6. a calibrated abstention threshold;
  7. filters by section type and by anthology text.

## Open questions

Snowball stems or spaCy lemmas for BM25 (spike S2).
