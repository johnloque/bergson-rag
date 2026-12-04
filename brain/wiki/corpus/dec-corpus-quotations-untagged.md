---
id: dec-corpus-quotations-untagged
type: decision
title: Leave quotations and footnotes untagged in the corpus
summary: 'bergson-synoptique #3 not fixed: quote marks cover Bergson''s own voices too, and footnote text
  is missing from the source.'
status: active
decided_on: 2026-12-04
created: &id001 2026-12-04
updated: *id001
verified: unchecked
entities:
- brick-tei-ingestion
- brick-ontology-graph
sources:
- src-user-direction-2026-12-04
rejected_options:
- heuristic quotation flag per chunk in bergson-rag
- manual annotation pass with source identification
- recovering footnotes from the source editions
---

## Context

Issue #3 asks for `note`/`quote`/`cit` tags. Measured on `raw/src` (2026-12-04): one footnote call, "(1)" in 1888_EDIC, with no note text; about 5,500 spans in straight quotes, 72 longer than 200 characters.

## Choice

Do nothing in the corpus. Quote marks cover other authors (Molière, Delage) but also Bergson's own prosopopoeias (Durée et simultanéité), staged objections, reported speech and quoted words, so tagging means a per-span attribution and source hunt. Missing footnotes need the source edition, not markup.

## Alternatives

- Heuristic quotation flag per chunk in bergson-rag (not pursued for now).
- Manual annotation pass (too costly for the benefit).

## Consequences

Accepts lim-unmarked-notes-and-quotes and answers q-recover-footnotes. Attribution is judged in context by the agent, notably during extraction (`critique` relation). Footnote references stay lost.
