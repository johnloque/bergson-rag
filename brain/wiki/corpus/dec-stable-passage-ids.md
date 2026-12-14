---
id: dec-stable-passage-ids
type: decision
title: Stable passage ids with content hash and id history
summary: 'Passage id = corpus_work_s<section>_p<paragraph in section> (bergson_1907_EC_s3_p15), content_sha per
  passage, id history in data/id_history.csv.'
status: active
created: 2026-12-02
updated: 2026-12-13
decided_on: 2026-12-13
verified: partial
verified_on: 2026-12-13
entities:
- brick-stable-passage-ids
- concept-passage
sources:
- src-audit-03-refactoring-plan
- src-audit-01-codebase-audit
rejected_options:
- keep sequential _p{n}/_c{n} ids
- corpus prefix only, numbering unchanged (bergson_1907_EC_p13)
- slash form bergson/1907_EC/12/3 (breaks frontend routes and bracketed citations)
---

Chosen by the user on 2026-12-13, in the same migration as task-prefix-passage-ids-with-the-corpus-id.
Paragraphs and chunks are numbered within their section, so an insertion shifts only its section. Each
passage carries `content_sha`; `scripts/build_id_history.py` matches old to new ids by hash, then by
position, and `scripts/migrate_ids.py` rewrites stored ids. The 2026-12-13 migration matched all 2,164
passages by hash. Old reports in eval/results keep legacy ids; the history translates them.
Checked after the Qdrant rebuild (28 min): replay 20261213T115841Z gives the reference scores to three
decimals; 5 hybrid rankings swap two neighbours, RRF ties that Qdrant breaks by point id (a UUID of the chunk id).
