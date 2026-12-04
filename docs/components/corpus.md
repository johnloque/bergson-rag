# Corpus and identifiers

Status as of 2026-12-02. Derived from `brain/wiki/corpus/`; the memory is the source of truth.

## In place

- **Source.** 8 TEI P5 files (Bergson's works, 1888–1934) fetched from `johnloque/bergson-synoptique`
  by `scripts/fetch_corpus.sh`. The text comes from the UQAC "Classiques des sciences sociales" (PUF
  reprints, 1948–1970); page breaks point to Gallica facsimiles.
- **Ingestion** (`src/ingestion/`). TEI → work / region / section / paragraph. Pages are resolved,
  including unnumbered ones ("entre les p. 86 et 87"). Verse is treated as paragraphs.
- **Chunking.** One chunk per paragraph, with no overlap, never crossing a section: 2,164 chunks,
  about 593,000 words.
- **Metadata.** `src/works.py` holds the titles and years of works and of anthology texts (ES, PM).
  `frontend/src/lib/works.ts` mirrors it by hand.

## Known limitations

- **Sequential ids** (`{work}_p{n}`, `{work}_c{n}`): inserting or removing one paragraph shifts every
  later id. This would invalidate the gold set, the conversation history and any future graph. It is
  the first point to fix before building an ontology.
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
  lemmas are computed but unused.

## To implement (phase 2, proposed)

1. Corpus commit pinned (done). Store each source file by hash, with a `sources.yaml` manifest (URL, commit,
   license, edition, facsimile).
2. Export to Markdown + YAML: one file per work or text, with a paragraph anchor and its page.
3. Stable ids: a readable `passage_id`, a `content_sha`, an `id_history` table, and the old ids kept as
   `legacy_ids`.
4. Fix the edition metadata; filter out heading-only paragraphs.
5. Build the index from these files only (`make index`). Two rebuilds must give identical ids and
   hashes, and the rebuild time must be measured.

## Open questions

Corpus redistribution license (UQAC terms), reference edition for page citations, date of the *Essai* (1888 or 1889), scope of the future personal media library.
