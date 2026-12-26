---
id: dec-trace-format
type: decision
title: 'Trace format: text layer, agent layer, question tree, calls logged by the server'
summary: 'One trace per question: verified relations of the text apart from signed moves of the agent,
  a tree rooted in q0, calls logged by the server; JSON in beta.'
status: active
created: &id001 2026-12-17
updated: 2026-12-27
decided_on: *id001
verified: checked
verified_on: *id001
entities:
- brick-mcp-server
- brick-generation-harness
- brick-retrieval-service
sources:
- src-user-direction-on-the-trace-format
- src-user-direction-on-the-dissect-v4-run-on-c01
- src-user-direction-on-the-two-modes-of-lexical-field
rejected_options:
- calls declared by the agent (the trace would say what the agent believes it did, and the passage-to-call link could not be checked)
- the API's SQLite in beta (the service would depend on the API's database, with migrations while the format still moves)
- calling the first layer `attested` (one run is not the ontology's attestation)
---

## Context

dec-query-time-reasoning-graph and dec-api-and-mcp-fronts ask for a trace in two layers, next to a question tree, written through one MCP tool that checks quotes.

## Choice

- One trace per question, append-only: a change of mind is a new move. Each write is atomic: one failing item and nothing is stored, every problem listed.
- Question tree: q0 is the user's question word for word; each node has a parent, a type (dec-query-typology-graph) or the kind `counter_check`, and an origin `skeleton` or `reading`; depth at most 3 below q0.
- Text layer: the relations knowledge/schema.yaml marks as extracted, ends made of words of the passage, a quote and its explicit cue, tied to a question. The server checks every quote word for word (typography forgiven, `[...]` for a gap) against a passage that a call of the trace returned.
- Agent layer, signed as interpretation: `raises`, `tension`, `links`, `answers`, `reshapes`, `sets_aside`; each rests on relations, moves or quotes, which are checked too. Question statuses follow from the moves.
- Every passage a call returned is used (the passage of a relation, or a quote a move rests on) or set aside by a `sets_aside` move whose note says why; stop is refused until none is left (user, 2026-12-17).
- Calls are logged by the server: search and read_span take a trace_id and the question_id they serve. read_span is not counted; the 41st search is refused. Stop needs at least one counter-check (dec-tree-building-beta-then-planned).
- Beta storage: one JSON file per trace in data/traces/, gitignored (q-corpus-license), behind a three-method store that SQLite can take over.

## Consequences

Code in src/trace/, tool `write_trace` in src/mcp_server/main.py. Display through the API and the beta data (task-collect-beta-data-on-trees-calls-and-satisfaction) read these files.

2026-12-18: lexical tools (dec-separate-harness-tools) log their passages in the call's `leads`, with `returned` empty. A lead cannot be quoted nor set aside, and needs no account, until read_span or search returns it. Their calls are outside the 40 searches, with a limit of 40 of their own.

2026-12-19, several queries per search, agreed with the user: one `search` takes one to four queries, each with its own `question_id` and `work_ids`, and each logged as a call of its own, so a question still leads to its passages. The limit of 40 counts queries, not `search` calls, since time and reading come with the query. Reservation is all or none, and one query that fails leaves none of them counted. A passage found by several queries is given once, with its rank in each, and is accounted for once.

2026-12-19, no repeated text, agreed with the user: in a trace, `search` gives a passage already given without its text, with `text_in`, the id of the first call that gave it. Already given means its beginning (words 0 to 800): by a successful earlier `search`, or a `read_span` from word 0; not by a `read_span` opened further on, a lead, or a call failed or still running. Only earlier calls count, or two searches run together would each send back to the other. The passage stays in `returned` of every call, so quotes and accounts are unchanged. `read_span` always gives the text: the way back when the agent no longer has it. Nothing changes without a trace.

2026-12-21, agreed with the user after exp-c01-rerun-with-the-harness-tools, where rules the server checks were followed and the others bent: a `sets_aside` move holds five passages at most; in a tree with a type 4 question, stop is refused while a work where uses_by_work found a term has neither a question of its own (`work`, one per question) nor a `sets_aside` move naming it in `works`. A marginal work can thus be left out, but not silently. Not checked: the quality of a reason, writing level by level, and works when uses_by_work was not called.

2026-12-21, agreed with the user: a natural stop is also refused while a question is open (neither answered nor reshaped, q0 and counter-checks included), or while a question about one `work` is answered and no passage of that work was read in the trace (a lead does not count). A stop for reason limit may leave questions open. The server cannot make an agent close its trace, since it does not see the final answer: in our runs an unclosed trace is a failed run (task-compare-the-harness-with-dissect-v3); an end-of-session hook in Claude Code only if the case occurs.

2026-12-21, report of astonishment, agreed with the user (dec-more-philosophical-dissect): a question, q0 included, may carry `expects`, what the agent expects and what would deny it. Since a call is refused for a question not yet written and the trace is append-only, it is older than every call for that question, though not than every reading. A move `astonishment` reports on a level and rests on at least one relation or quote; `raises` and `reshapes` may rest on it. No existing move could hold an expectation, nor a "nothing changes". Neither is required by the server: the test counts what is missing before any refusal is added.

2026-12-24: `expects` is now `hypothesis`, and `astonishment` reports on the texts (dec-reports-on-the-texts-not-on-the-agent).

2026-12-24, format 2, agreed with the user (task-record-the-whole-inquiry-in-the-trace), so that the display guesses nothing:

- Lexical calls keep their answer (`result`), need a trace and a question, and may say what is looked for (`looking_for`).
- `from_words` (queries and lexical calls) and `from_leads` (questions) name a word or a lead and the call that returned it, checked. The link says returned and used, not caused.
- `verdicts` on `astonishment` and `answers`: confirmed, partly, refuted, open; the last one holds. Several in one move: each with its note and evidence. Required for a natural stop.
- `answer`, once after the stop: ranked passages, paragraphs with the moves they rest on; the server finds and checks the quotes.
- `left_out`: settled children an answer does not rest on, returned by write_trace, not stored, never a refusal (a child may rightly change nothing). A second list for the final page (`beyond_q0`) was dropped: it came too late to act on, and `parts` already names the moves.

2026-12-24, after the whole C09 session with v7, where the agent declared no link, agreed with the user: the server itself notes in `repeated_words` the words an earlier lexical call returned and that a query or lexical call says again in the same form, those of the user's question excepted. A fact, still not a cause. `from_words` remains for a changed form; `from_leads` is unchanged, since a likeness of wording would be a guess.

2026-12-24, inflected forms, wanted by the user if they bring few false links: `repeated_words` also takes a single word said in an inflected form (`as`), when the lexical index gives that form one lemma at least 95 times in 100. Measured on 180 recorded queries: 58 links by the same form; 13 more by lemma, one of them false ("l'univers dure" for the adjective "dur", 87 in 100), which the threshold leaves out. The rule as coded gives 72 links by the same form (expressions included) and 10 by lemma. The threshold was set on these few cases. Compounds are not cut, expressions are matched in the same form only, and families (conventionnel, convention) stay with the agent.

2026-12-24, wanted by the user: the server also notes in `repeated_terms` the terms put to an earlier lexical call that a query says again (`term`, `calls`, `as` for an inflected form). Unlike `repeated_words`, the terms of the user's question count: the agent chose to look into them. On C09 v7 the only query that says "fictif" again is the user's question word for word, which the display says.

2026-12-26, format 3 (dec-every-sub-question-says-what-it-starts-from): every new question is created by one `raises` move resting on one starting point, a passage, a lexical result (`call`, and a `word`, `work` or `group`) or an earlier conclusion. `origin` and `from_leads` are no longer written.

2026-12-27, agreed with the user after conversation 7 showed only two paragraphs: in t-20261226-1703ade2 the agent recorded the beginning of its page, the only one kept, and said so in its last message, which nobody relayed. The server now refuses a page that cites fewer than half of the passages it ranks (7 of 7 missing there, 1 at most in the eight other pages). A page without its end may still pass; in the chat, where the agent is stopped once its page is recorded, the rest would then be lost. The trace is untouched; the conversation holds the whole answer (`partial_page` in its part `run`).
