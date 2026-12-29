---
id: task-refactor-the-home-page
type: task
title: Refactor the home page
summary: Home page redone, with a logo that holds a stylised, low-resolution image of Bergson.
status: done
done_on: 2026-12-29
priority: p1
created: &id001 2026-12-29
updated: *id001
entities:
- brick-frontend
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Asked by the user on 2026-12-29. Page: frontend/src/routes/Landing.tsx. The name « Bergson RAG » in the sidebar should take the same logo: do it after, or with, task-refactor-the-sidebar. To check first: which portrait to start from, and its rights, since the code and the page are published.

2026-12-29: track A chosen (dec-sidebar-water-green-and-pixel-portraits), nothing coded; same branch as task-refactor-the-sidebar.

- Material in data/harness/portraits/ (out of git): the two photographs, px3.py (tones and retouches by region: brows, moustache, hair, shaded side of the face), gen.py (grids, shoulders extended beyond the frame), mk.py (fonts in the mock-ups), shot.cjs (screenshots). Run from that folder with the project's Python.
- To do: a finer grid, chosen by eye with the user (try 64 to 88 columns); the left shoulder is cut straight at the edge of the drawing; a grid of its own for 16 px.
- Animation on leaving, not on arriving: square by square in the mock-up takes about 2 s, too long for a click (aim under 1 s in all with the turned page). With prefers-reduced-motion, go straight to the next page. The keyboard must work too, and a second click must not wait.
- No new dependency without asking. favicon.svg is still the default one of Vite.
- The page shows once per session (sessionStorage `bergson_seen_landing`): clear it to look again.

2026-12-29, later: coded, seen and approved by the user. frontend/src/home/ (portraits.ts: the grids; leave.ts: quake and tear; home.css), Logo.tsx, favicon.svg. The grids come from data/harness/portraits/fin2.py and fin3.py (out of git).
