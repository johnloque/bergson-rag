---
id: rule-form-of-a-passage-reference
type: rule
title: Form of a passage reference
summary: Every reference shown to the user names the work, the year, the page and the paragraph number.
status: active
created: &id001 2026-12-25
updated: *id001
verified: unchecked
entities:
- brick-frontend
- concept-passage
sources: []
severity: mandatory
verification: No short id (s5_p22) and no reference without its work, year, page and paragraph number on the screens.
applies_to:
- brick-frontend
derives_from:
- dec-standalone-graph-component
---

## Statement

Asked by the user on 2026-12-25 ("always"). Everywhere a passage is named to the user: answer, notes of the reflection, question tree, side panel. For example: *Durée et simultanéité*, 1922, p. N, § 22.

- The paragraph number is that of the passage id (`..._s5_p22`: § 22). It starts again in each section (src/ids.py), so it does not identify a passage without the page.
- A short id written by the agent in a note (`s5_p22`) is shown in this form when it names one passage only. Otherwise it stays as written: never guessed (task-replace-the-chat-shell-with-assistant-ui).
- Not applied yet: `shortRef` in frontend/src/inquiry/model.ts gives the year and the page only, `longRef` the title and the page. To do at step 3 of that task; /enquetes changes too, since it shares them.

## Rationale

A reader finds the passage in the book without knowing the ids, and two works are not confused.
