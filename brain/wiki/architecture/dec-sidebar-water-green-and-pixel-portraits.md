---
id: dec-sidebar-water-green-and-pixel-portraits
type: decision
title: Water-green sidebar, home page and logo with pixel portraits of Bergson
summary: Sidebar in pale water green; home with the 1878 portrait in pixels, turned into the mature one on leaving; the mature one alone in the logo.
status: active
created: 2026-12-29
updated: 2026-12-29
decided_on: 2026-12-29
verified: partial
verified_on: 2026-12-29
entities:
- brick-frontend
sources:
- src-user-choices-for-the-sidebar-and-the-home-page
rejected_options:
- 'bar B: stronger green, dark current conversation, saffron button'
- 'bar C: rounded sheet with a band and a date under each title'
- 'logo B: face in saffron lines on dark pine'
- 'logo C: halftone dots, centred page'
- portrait of 1927 credited to Gerschel, whose author is uncertain
---

## Context

Mock-ups, out of git: data/harness/barre-maquette.html and data/harness/accueil-maquette.html (track A of each). Not coded yet.

## Choice

- Bar: ground #c3e4dc, text #12302d, secondary text #35544e, hover #b0d8ce, focus ring #0b5c53. The current conversation takes the colour of the page (#edf2f1) and joins it on the right edge. Titles on two lines, grouped by period. « Nouvelle conversation » in pine, the colour of the actions; saffron stays with Bergson's texts. Contrasts computed in the mock-up: 5.8 or more. The « Menu » bar of narrow screens takes the same ground.
- Home: full page in the same water green, text on the left, large portrait at the edge, four tones (#103d38, #0b5c53, #6eafa2, #f8fbfa). Finer pixels than the 44 x 34 of the mock-up, which the user finds too coarse.
- At rest, the portrait of 1878. On « Commencer » or « Lire le guide » only: it turns fast into the mature portrait, square by square, then the page turns onto the next one.
- Logo, sidebar and tab icon: the mature portrait alone.

## Portraits and rights

As given by Wikimedia Commons (records read on 2026-12-29):

- Pierre Petit (died 1909), 1878, detail of a class photograph of the École normale: File:Henri_Bergson_1878.jpg, public domain.
- Henri Manuel (died 1947), undated, Bain collection of the Library of Congress (ggbain.38388): File:Henri_Bergson_02.jpg, public domain; "No known restrictions on publication" as quoted by Commons, the Library's own record could not be opened.

Only the drawings in squares go in the repository, not the photographs; name photographers and sources in the docs.

## Consequences

- Replaces the old rule of no face on the home page (docs/legacy/ROADMAP.md, Sprint 8, and the comment of frontend/src/components/AbstractGraphic.tsx, to remove).
