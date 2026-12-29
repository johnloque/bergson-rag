# Corpus and identifiers

Status as of 2026-12-29. Derived from `brain/wiki/corpus/`; the memory is the source of truth.

## In place

- **Source.** 8 TEI P5 files (Bergson's works, 1888–1934) fetched from `johnloque/bergson-synoptique`
  by `scripts/fetch_corpus.sh`. The text comes from the UQAC "Classiques des sciences sociales" (PUF
  reprints, 1948–1970); page breaks point to Gallica facsimiles.
- **Rights.** In the public domain in France. The library claims nothing on such contents, only the layout of its files; it asks
  to be contacted before a redistribution and to be named with the page of origin, which the readers' archive does (`LICENCES.txt`).
- **Ingestion** (`src/ingestion/`). TEI → work / region / section / paragraph. Pages are resolved,
  including unnumbered ones ("entre les p. 86 et 87"). Verse is treated as paragraphs.
- **Chunking.** One chunk per paragraph, with no overlap, never crossing a section: 2,164 chunks,
  about 593,000 words.
- **Identifiers** (`src/ids.py`). Corpus, work, section, then the paragraph's number within its
  section: passage `bergson_1907_EC_s3_p15`, chunk `bergson_1907_EC_s3_c15`, section
  `bergson_1907_EC_s3`. An inserted or removed paragraph only shifts its own section. Each passage
  carries a `content_sha`; `data/id_history.csv` maps old ids to new ones (`scripts/build_id_history.py`
  after a re-ingestion, then `scripts/migrate_ids.py` on the stored ids). Two ingestions give identical
  ids and hashes.
- **Metadata.** `src/works.py` holds the titles and years of works and of anthology texts (ES, PM).
  `frontend/src/lib/works.ts` mirrors it by hand.

## Known limitations

- **Images not pinned.** The corpus is pinned at bergson-synoptique `039143d` by
  `scripts/fetch_corpus.sh` (bump it deliberately, then re-ingest), but the Qdrant Docker image
  (`latest`) and `torch` are not.
- **Text and pagination come from different editions.** Cited pages follow the facsimile edition, not
  the edition the text comes from. Not checked against the facsimiles yet.
- **No footnotes, quotations not marked up.** Bergson's voice cannot be told apart from the authors he
  quotes. Accepted (decided on 2026-12-04): quote marks also cover Bergson's own staged voices, so
  the agent judges attribution in context, and footnotes are not recovered.
- **Metadata errors.** *Le Rire* is dated 1932 against a 1924 edition. The EDIC `sourceDesc`, the
  1907_EC apostrophes and the untyped divs of 1900_R and 1922_DS are fixed in the pinned corpus.
- **Noise.** 39 chunks are under 20 words (headings encoded as paragraphs, e.g. "I", "II"). The spaCy
  lemmas feed the lexical index (`scripts/build_lexicon.py`), not search; some are wrong, so `uses_by_work`
  shows the forms it counted. One error is corrected when that index is built: *vivant* read as a verb (181 times).

## To implement

Phase 2 is closed: corpus pinned, stable ids. The Markdown export is dropped (decided on 2026-12-28). Left, without urgency:

- a `sources.yaml` manifest (URL, commit, license, edition, facsimile), when a second author is added;
- fix the edition metadata; filter out heading-only paragraphs.

## Open questions

Reference edition for page citations, date of the *Essai* (1888 or 1889), scope of the future personal media library.
Rights on the two last books (1932, 1934) outside France, the United States first; the library not known to have been contacted.
