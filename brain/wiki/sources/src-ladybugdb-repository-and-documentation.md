---
id: src-ladybugdb-repository-and-documentation
type: source
title: LadybugDB repository and documentation
summary: Licence, release pace, main authors and open issues of LadybugDB, read on 2026-12-08.
origin: external
kind: repo
access: https://github.com/LadybugDB/ladybug
consulted_on: 2026-12-08
entities:
- stack-ladybugdb
---

- MIT. Python package `ladybug`, 0.23.1 of 2026-11-29; fifteen releases since the end of July. Repository created in October 2025 from Kuzu.
- Two authors wrote most of the commits since September 2026 (361 and 243).
- Open issues that matter here: 1241 (word index after a crash), 1190 (`algo` on macOS arm64), 843 (file that can no longer be opened, macOS arm64, seen on 0.19.1), 1677 (recall lost by filtered HNSW at 0.1% selectivity on 100,000 vectors; not seen on our corpus).
- 1706: extensions of releases up to 0.18 were removed from the download server.
