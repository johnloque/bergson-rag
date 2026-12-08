---
id: src-spike-s1-measurements
type: source
title: Spike S1 measurements
summary: 'LadybugDB 0.23.1 against Qdrant 1.19.0 on 2,164 passages: rankings, filters, build time, kills,
  concurrency, small graph.'
origin: internal
kind: report
access: eval/scripts/compare_stores.py for rankings, filters, latency and build time; the crash, concurrency
  and graph tests were run in the session of 2026-12-08, scripts not kept
consulted_on: 2026-12-08
entities:
- stack-ladybugdb
- stack-qdrant
---

Machine: M1 Pro, 16 GB. LadybugDB 0.23.1, same vectors as Qdrant. 36 answerable questions, grades of batch 1 included (branch of the pooled judgments), central passages only in recall.

- recall@10 / nDCG@10, words: Qdrant 0.861 / 0.640, LadybugDB 0.861 / 0.653 with its French stemmer or our stems. Hybrid: 0.972 / 0.718 and 0.972 / 0.713 (p = 0.31).
- Vector search returns the exact top 10, with and without a work filter (36 questions, 8 works), by full scan and by HNSW; same for Qdrant. Word search under filter is exact.
- Rankings identical on a second pass and on a second build. Hybrid without reranking: about 10 ms, Qdrant 12 ms.
- Build from stored vectors: 8 s, 62 MB. Encoding the passages with BGE-M3 is the same work for any store and takes over 10 min (stopped before the end): keep the vectors to rebuild quickly.
- 50 kills at random moments during inserts: no acknowledged row lost, the 2,164 passages intact, file always reopened; 641 of 641 added rows missing from the word index without checkpoints, 232 of 444 with one every 20 rows; 0 missing after an index rebuild.
- 300 cycles of insert, search, delete: no error. Two writing processes: refused by a file lock. One writer and read-only processes: both open.
- Graph of 2,151 passages, 3,512 nouns, 70,206 mentions: loaded in 0.7 s, passages sharing nouns in 2 ms (median). PPR with scipy, 50 iterations: 7.5 ms.
