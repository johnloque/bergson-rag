---
id: task-monitoring-page
type: task
title: Monitoring page
summary: 'Local page on the use of the tool: conversations, messages, tool calls, works of the passages
  read, time, cost; read from the stored data.'
status: done
done_on: 2026-12-29
priority: p1
created: 2026-12-28
updated: 2026-12-29
entities:
- brick-frontend
- brick-http-api
- brick-call-tracing
- ms-phase8-interface
milestone:
- ms-phase8-interface
---

Asked by the user on 2026-12-28. No new table: data/app.db (`conversations`, `chat_messages`, whose parts hold cost and seconds) and the JSON traces (calls with tool, time, ms, passages returned; relations, moves, answer) hold everything. Read only; nothing leaves the computer.

Indicators agreed with the user on 2026-12-28: activity by day; calls by tool; passages by work, returned, read and cited, next to the share of each work in the corpus; time and cost per answer; inquiries finished, interrupted or failed; make-up of the question trees, when there are any (questions per tree, depth, types, counter-checks, starting points, verdicts). The look of the page matters to the user: use the frontend-design and dataviz skills. Overlaps task-trace-metrics, which stays about quality.

2026-12-29, done and merged (PR #116): dec-page-of-use-reads-what-is-stored. Left, with task-make-the-tool-installable-by-someone-else: a new archive so that readers get the page, then a word in the README.
