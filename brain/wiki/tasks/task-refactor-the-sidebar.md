---
id: task-refactor-the-sidebar
type: task
title: Refactor the sidebar
summary: Better design of the sidebar and a lighter colour, near a water green, in place of the dark green.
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

Asked by the user on 2026-12-29 (« plus proche d'un vert d'eau par exemple »: an example, not a fixed colour). Today: light text on a dark green, the same at the top of narrow screens. A light ground turns the text, the current conversation and the focus ring around: check their contrast. Agree on a mock-up before the code; frontend/src/components/Sidebar.tsx.

2026-12-29: track A chosen (dec-sidebar-water-green-and-pixel-portraits), nothing coded. Branch feat/sidebar-and-home.

- Files: Sidebar.tsx, AppShell.tsx (the « Menu » bar), Wordmark.tsx, a set of tokens beside `.on-dark` in index.css. `.on-dark` stays: BookPile.tsx uses it.
- Keep: new conversation, guide, sources, list, rename, delete, page of use, width by dragging, buttons shown on touch screens. The buttons must no longer take room from the titles when hidden.
- Periods come from `created_at` of the list.
- Look at it wide and narrow, with none, few and many conversations, beside /suivi and a conversation, on a copy of the data (BERGSON_DB_PATH). Show the user before any commit.

2026-12-29, later: coded, with a second pass for contrast; seen and approved by the user (Sidebar.tsx, sidebar.css, lib/periods.ts).

Prompt to resume, asked for by the user on 2026-12-29 (in French, to paste as it is):

```text
Reprends la barre latérale et la page d'accueil de Bergson-RAG, sur la branche feat/sidebar-and-home
(des notes non commitées t'y attendent : garde-les). Lis dec-sidebar-water-green-and-pixel-portraits,
task-refactor-the-sidebar et task-refactor-the-home-page. Mes choix sont faits, ne les rouvre pas.

1. Montre-moi d'abord le portrait de 1878 et le portrait mûr en pixels plus fins, en deux ou trois
   résolutions, avec le logo à 16 et 32 px. Je choisis avant que tu codes l'accueil.
2. Code la barre (piste A) et la barre « Menu » des écrans étroits. Aucune fonction ne disparaît.
3. Code l'accueil : portrait de 1878 au repos ; au clic sur « Commencer » ou « Lire le guide », il
   devient vite le portrait mûr, puis la page se tourne. Moins d'une seconde en tout, rien si les
   animations sont réduites. Le portrait mûr seul dans le logo et l'icône de l'onglet.
4. Regarde le résultat dans le navigateur, en grand et en étroit, avec aucune, peu et beaucoup de
   conversations, à côté de /suivi et d'une conversation, sur une copie des données.

Contraintes : suis le skill frontend-design ; n'écris pas dans data/app.db, les traces ou Qdrant ; ne
lance pas tests/test_indexing.py ; aucune session payante de Claude ; pas de nouvelle dépendance ni
d'autre image téléchargée sans me demander ; les photos restent hors du dépôt. Montre-moi le résultat
avant de commiter. Tests, docs et mémoire à jour dans le même commit.
```
