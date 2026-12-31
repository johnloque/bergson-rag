# Architecture: service, MCP, API, interface

Status as of 2026-12-29. Derived from `brain/wiki/architecture/`; the memory is the source of truth.

## Direction

An agent with its own harness does the generation and interpretation. Bergson-RAG becomes a local
retrieval service that needs no LLM and exposes the corpus through MCP. Corpus excerpts may reach the
hosted agent, including for relation extraction.

Two kinds of client:

- **Claude Code** (or another MCP client) connects directly to the MCP server;
- **the web interface**, a low-priority client, drives one of two generation backends that call the
  same MCP tools: an **OpenCode** headless server (local model or cloud provider) or the user's own
  **Claude Code** run headless.

## In place

- **HTTP API.** FastAPI (`src/api/`): the chat (the user's own Claude Code, or a replay), the list of conversations, the traces of inquiries, the lexical analyses and the figures of use, read only. It does not search: the agent does, through the MCP server.
- **Persistence.** SQLite (SQLModel): conversations and chat messages (`src/api/models.py`).
- **Web interface.** React 19, Vite, Tailwind 4, TanStack Query (`frontend/`): the chat and its conversations, the display of an
  inquiry, a guide (`/guide`), the sources (`/guide/sources`) and the use of the tool (`/suivi`), described below.
  Fonts served by the app (Bricolage Grotesque, Literata); colours are tokens in `src/index.css`.
- **Models in the process that searches** (the MCP server); no separate model service.
- **Docker** only for the Qdrant of a development setup.
- **CI**: ruff, fast pytest, oxlint, vitest, build.
- **Trial MCP server** (`src/mcp_server/`, spike S5), with the trace tool, described below.

The routes, tables, screens and services tied to local generation and LLM judges were removed on
2026-12-04 (see `generation.md`), the search without an agent, with its routes, screens and tables, on 2026-12-26.
Their tables (`generations`, `evaluations`, `chunk_judgments`, `turns`, `retrieved_chunks`, `included_neighbor_chunks`)
stay in an existing dev database, unread.

## MCP trial server

A layer over the retrieval engine and the lexical service: same ranking, no LLM call. Five read-only
tools, and one that writes the agent's trace:

| Tool | Arguments | Returns |
|---|---|---|
| `search` | `queries` (1 to 4, each with its `query`, and optional `work_ids`, `question_id` and `from_words`), `k` per query (5 by default, 10 at most), `trace_id` (optional) | The best passages of each query, each passage once, with its id, a ready-to-use reference, its verbatim text (or `text_in`, see below) and its rank in each search that found it |
| `read_span` | `passage_id`, `start_word` (0 by default), `trace_id` and `question_id` (optional) | Up to 800 words of one passage from that word |
| `uses_by_work` | `term`, `work_ids` (optional), `family` (true by default), `leads_per_work` (2 by default, 24 at most in all), `trace_id` and `question_id` (required), `from_words` and `looking_for` (optional) | Occurrences and rate per 10,000 words in each work, the forms counted, and leads: passage ids with a 20-word extract |
| `cooccurrence` | `terms` (1 to 4), `work_ids` (optional), `limit` (10 by default, 24 at most), `trace_id` and `question_id` (required), `from_words` and `looking_for` (optional) | For one term its partners, for several every pair: shared and expected sentences, G2, the same within each work, and leads (one per partner, 12 at most for pairs) |
| `lexical_field` | `terms` (1 to 4, taken together), `mode` (`term` by default, or `concept`), `limit` (20 by default, 50 at most), `trace_id` and `question_id` (required), `from_words` and `looking_for` (optional) | From a term, the nearest words of the corpus with similarity and total; from a concept, the words over-represented in its passages, grouped, with occurrences inside and expected, passages and total, and the expressions that stand out. No passage, nothing by work |
| `sort_uses` | `term`, `work_ids` (optional), `correct_form` (false by default), `family` (false by default), `trace_id` and `question_id` (required), `from_words` and `looking_for` (optional) | Occurrences grouped by context, 2 to 6 unnamed groups, each with its size, works, forms and 2 to 5 short contexts (leads); the silhouette beside that of a cloud without groups; the link of the groups with forms and works. Under 20 occurrences, contexts only |
| `write_trace` | `trace_id` (omitted to open), `question`, `types` and `hypothesis` when opening, then `questions`, `relations`, `moves`, `stop`; last, alone, `answer` | The trace id, the ids stored, the calls left, the open questions, the passages unaccounted for, the works not covered and the children an answer leaves out (`left_out`) |

`search` returns a passage whole up to 800 words, which covers 97 % of the corpus. A longer one is cut to
its beginning and marked `truncated`; `read_span` with `start_word` set to the returned `end_word` gives
the rest. The audit plan asked for 80-word excerpts; whole passages keep Bergson's argument in view. On 54
long passages, choosing the part closest to the question kept the key sentence no more often than taking
the beginning (indicative: one sentence per passage, picked by the agent).

In a trace, a passage whose beginning an earlier call gave (a `search`, or a `read_span` from word 0) comes
back without its text: `text_in` names that call. It still counts as returned by the new call, and
`read_span` gives the text again, outside the 40 searches. On the seven C01 queries sent in three calls, 7
texts of 63 are left out: 136,840 characters instead of 149,624 (-9 %), same rankings, same time.

Every tool answers in JSON without indentation: 4 % less for `search` (130,978 characters on the same calls,
about 85 % of them passage text), about 30 to 40 % less for `uses_by_work` and `cooccurrence`. A null, a zero or an empty list that tells
something stays (`g2`, `absent_from`, `truncated`); `call_id` is left out when there is no trace. This serves
clients that read the text version. Claude Code (2.1.353) gives its model the structured version, which it
compacts itself: there, only the texts left out make an answer shorter.

Claude Code replaces an MCP answer over some 50,000 characters by a 2 KB preview (measured on 2.1.353: 45,000
pass, 52,000 do not), unless the tool declares more. `search` declares 250,000 (`anthropic/maxResultSizeChars`
in its `_meta`), above its longest answer: four queries of ten passages, 104,285 characters, reach an isolated
`claude -p` whole. Another client may have a limit of its own.

The server also tells the agent to quote word for word, to give the passage id of every quote, and to say
when the passages do not answer.

**Trace of a reasoning** (`src/trace/`): one JSON file per question in `data/traces/` (`--traces` to
change it), gitignored since it holds quotes. A search or read_span given a `trace_id` and a
`question_id` is logged in that trace by the server, each query of a `search` as a call of its own.
`write_trace` adds questions of the tree (rooted in
the user's question, `q0`), relations the passages state and the agent's moves, signed as interpretation.
Every quote is checked word for word against a passage that a call of the trace returned, relations
against `knowledge/schema.yaml`, the tree against its rules; one failing item and nothing is stored.
A question may carry a `hypothesis`, a claim about the texts written before any call for it; an `astonishment` move says
what the passages read make of it and what in them is astonishing in its light, and rests on at least one relation or quote. Neither is required.
Searches are capped at 40 per trace, one per query; a `search` asking for more than what is left runs none. A trace closes with at least one counter-check, and only when
every returned passage is used (in a relation or a quote) or set aside by a `sets_aside` move that says why,
five passages at most under one reason. When a question of type 4 is in the tree, every work where
`uses_by_work` found a term must also have a question of its own (`work`, one per question) or be set aside
(`works`); `uncovered_works` lists those left. Nothing is asked if `uses_by_work` was not called. A natural stop also needs
every question answered or reshaped, and at least one passage read in each work that a question answers for; a
stop at the limit of 40 may leave questions open. The server cannot force an agent to close its trace.

Since format 2 (`"format": 2`, 2026-12-24) the trace holds what a display would otherwise have to guess; older
traces have no `format` and stay readable, an absent field meaning "not recorded":

- a call of a lexical tool keeps its answer (`result`: words, groups, counts, extracts) and, optionally, what is looked
  for in the texts (`looking_for`). These tools refuse a call without `trace_id` and `question_id`;
- a query or a lexical call names the words it takes from an earlier lexical call (`from_words`: word and call id), a
  question, in format 2 only, the leads it starts from (`from_leads`: passage and call id). The server checks that the call returned them; it
  cannot tell whether they were the cause, nor whether a link is missing;
- `repeated_words`, noted by the server: words an earlier lexical call returned and that the call says again, those of the
  user's question excepted: in the same form, or in an inflected one (`as`: *systèmes* for *système*) when the lexical
  index gives that form one lemma at least 95 times in 100. Never another word of the family;
- `repeated_terms`, noted by the server on a query: the terms put to earlier lexical calls that it says again, with those
  calls (`term`, `calls`, `as`). Those of the user's question count too, since the agent chose to look into them;
- `verdicts`, on `astonishment` or `answers`: `confirmed`, `partly`, `refuted` or `open` for a question's hypothesis. A move
  that judges several questions gives each its note and, unless `open`, its evidence. The last verdict holds. A natural stop
  needs one for each answered question that has a hypothesis;
- `answer`, once, after the stop: the ranked `passages`, and the page in `parts`, each with the moves it rests on. The
  server finds the passage of each quote (`src/trace/citations.py`) and refuses a quote that no cited passage holds. It also
  refuses a page that cites fewer than half of the passages it ranks: an agent once sent only its first two paragraphs. A
  page that lacks only its end may still pass.

Since format 3 (`"format": 3`, 2026-12-26) every new question, counter-checks included, says what it starts from. It is
created by exactly one `raises` move of the same call, whose `note` says what there calls for the question and whose
`rests_on` holds exactly one starting point:

| Starting point | Written as | The server checks that |
|---|---|---|
| A passage | `{passage, quote}`, or the id of a relation | the quote is in the passage, which an earlier call returned |
| A result without passage | `{call}`, with at most one of `word`, `work`, `group` | the lexical call has answered, and gave that word, work or group |
| A conclusion of the agent | the id of an `astonishment`, `tension`, `links` or `answers` move | the move is older than the question |

The kind is deduced, never declared. `origin` and `from_leads` are no longer written; older traces keep theirs. The server
cannot check that the starting point gave rise to the question: one found afterwards passes.

`left_out` is computed, not stored: for each answered question, the settled children on which its answer does not rest,
directly or not. It is a hint given while the agent can still write the answer again, never a refusal.

**Display of a trace.** Three read-only routes of the HTTP API (`src/api/traces.py`, `src/api/lexicon.py`), no LLM and no model loaded:

| Route | Returns |
|---|---|
| `GET /traces/{id}` | `trace`, the stored file unchanged; `computed`; the reference of each passage met, without its text |
| `GET /traces/{id}/passages/{pid}` | The text of a passage the trace met, with the places of the quotes of the answer and of the inquiry |
| `GET /lexicon/{analysis}?term=` | `specificities`, `neighbours`, `uses` or `associations` of a term, computed at the reader's request, never written in a trace; `passages`, the references of the leads of the associations |

`computed` (`src/trace/view.py`) stays apart so that the display never passes a deduction for a record: last verdict and
last answer of each question; words taken up, `recorded` by the server or `recomputed` by the same rule for an older
trace; leads later opened by `read_span`; terms, with the forms the final page says; `starts`, what each question starts
from and the questions that share it (`src/trace/starts.py`; a question left out did not record it); `near_copies`, the
queries that nearly repeat a passage the inquiry had not met: six words in a row, or 70 % of at least five words of its
own within 30 words of the text. On the 157 queries recorded by 2026-12-26 it marks 23, about 2 wrongly. A call counts as earlier only if it
had answered when the later one was asked. The API reads `data/traces/` (`BERGSON_TRACES` to change it).

The interface shows it beside its conversation, or alone at `/enquetes/:id`, an address no page links to: it is the way
to an inquiry made outside the chat (`frontend/src/inquiry/`): answer, question tree and, folded, the journal of the
calls in the order they were made, each leading to its question; then the path of a passage or the window of a term. These components take the data as props and emit clicks, so that they fit an assistant-ui thread.
Every reference shown names the work, the year, the page and the paragraph number (`frontend/src/inquiry/references.ts`).
A short id written by the agent in a note (`s5_p22`) takes this form when it names one passage only, or when the supports
of its move settle it; otherwise it stays as written.

**Window of a term** (`TermWindow.tsx`). Each tab opens on the question its tool answers and one sentence; what it
computes, how to read it and what it does not prove unfold on a click (`ToolNote`, texts of `tools.ts`).

- "Parcours" (`TermFlow.tsx`): the tools asked about the word, then one row per later search or reading that takes
  something up. `flowOf` (`model.ts`) gives each row its boxes and links: words or lead, question, call, passages, what the
  agent kept. A line is solid when recorded, dashed when the agent declared it, dotted when a word only comes back. A box
  under the pointer dims the other branches of its row. Calls none of whose passages is cited are folded; without the
  final page nothing is said to be uncited. Under 1,080 px, a row is a card read downwards, without the lines.
- "Associations": shared sentences against what chance would give, by work, with an extract. An extract opens its passage
  only when the inquiry met it.
- "Types d'emploi": the groups of `sort_uses`, after the clearness of the cut and that of a set without groups. The tab
  exists only when the agent sorted the uses: nothing here computes it.

**Uses by work** are sorted by date of the work, number of uses or rate per 10,000 words; the bars show the measure
sorted by.

**Guide and sources** (`frontend/src/routes/Guide.tsx`, `Sources.tsx`). What the interface says of each tool is written
once, in `frontend/src/inquiry/tools.ts`: name, question it answers, one sentence, what it computes, how to read it,
what it does not prove, what no trial has established, and an example computed on the index on 2026-12-26 (to check
again when the corpus or a tool changes). `ToolGuide.tsx` shows them, whole in the guide, without the example around a word. No text of the guide supposes that a conversation
is known. The sources repeat titles, dates, editions, facsimiles and lengths in `frontend/src/lib/works.ts`, which
`tests/test_works_ts.py` checks against `src/works.py`, the XML and the chunks.

**Use of the tool** (`GET /monitoring`, `src/api/monitoring.py`; page `/suivi`, `frontend/src/monitoring/`). Counted at each
request from the conversations and the traces; nothing is written there, no model, no Qdrant.

- **The conversations of the sidebar, no more and no less**: a replayed one counts like the others, its cost and time not
  recorded; a trace made outside the chat is not counted, nor one whose conversation was deleted.
- **From the traces of these conversations**, each once: calls, median and 95th percentile of the time by tool (from 20 calls); passages read and cited by work,
  each once per inquiry (read: the text was given to the agent, by `search` or `read_span`; every passage cited is among them), against the share of the work in the passages of the corpus; shape, types, starting points and
  verdicts of the question trees.
- **From the messages**, so from the chat alone: cost and time of each answer (an answer split by remarks is one), and how
  it ended. A message keeps the id of the last inquiry of its thread, and tells it only while it has no answer.
- **Not recorded is not zero**: citations and verdicts of the first traces, cost of a stopped agent or of a replay, traces that cannot be
  read are counted apart. A book is drawn as thick as its part of the corpus, its bar as long as its share of
  the passages read, with a line at the share expected; beside it, its passages in squares. The page
  concludes on the gap, in words and in « fois sa part », from 10 inquiries and 50 passages.
- **Period**: `since` and `until`, both days included, narrow every figure; an inquiry is dated by its answer. The page keeps
  them in its address (`?du=…&au=…`).
- **Comment by Claude** (`src/api/commentary.py`, instructions in `commentary.md`): a button, never the page by itself, has the
  user's Claude Code write a few sentences per section. `GET /monitoring/comment` gives the one kept for these figures,
  `POST` asks for it. Claude gets the figures alone (no question, no answer), has no tool, and the share of a book only when
  the page shows one. The comment is kept in `commentaires.json`, in `BERGSON_CHAT_FOLDER`, with a digest of the figures: it no
  longer shows once they change. At most 0.50 $ and 3 minutes; 0.05 $ and 10 s on the one real trial (2026-12-28). Needs
  `BERGSON_CHAT_ENGINE=claude`; without it there is no button.
- The charts are plain HTML, with no library: one stop of the Tab key per chart, then the arrows; the figures the charts do
  not print also stand in a table.

**Chat** (`src/api/chat.py`, pages `/new` and `/c/:id`). The engine is chosen by hand and shown on the page; without a
choice the page says so. One engine never takes over from the other.

- **`claude`**: the API runs the user's installed and signed-in Claude Code, and never reads a credential. Start the MCP
  server first (`make mcp`), then the API, where Claude Code is installed:
  `BERGSON_CHAT_ENGINE=claude uvicorn src.api.main:app --timeout-graceful-shutdown 3`. Each message uses the user's Claude plan or credit.
- **`replay`**: a recorded session at its own pace, free (`?vitesse=4` in the address goes four times faster):
  `BERGSON_CHAT_ENGINE=replay BERGSON_REPLAY_SESSION=<file written by eval/scripts/run_harness.py> uvicorn ...`.

Without the last option of uvicorn, stopping the API waits for the end of an inquiry that a page follows.

| Setting | Default |
|---|---|
| `BERGSON_CLAUDE` | `claude` |
| `BERGSON_CHAT_MODEL`, `BERGSON_CHAT_EFFORT` | `claude-opus-5-6`, `medium` |
| `BERGSON_CHAT_BUDGET_USD` | `3`, for each message; Claude Code's own estimate, which one turn may pass |
| `BERGSON_CHAT_MINUTES` | `20`, for each message |
| `BERGSON_MCP_URL` | `http://127.0.0.1:8200/mcp` |
| `BERGSON_CHAT_FOLDER` | `~/.bergson-rag/chat`; outside the repository, whose `CLAUDE.md` is not for this agent |

The server owns the thread and streams its state (Assistant Transport); a run goes on without a reader.

| Route | Does |
|---|---|
| `GET /chat` | The engine, its model, and what keeps it from answering |
| `POST /chat` | Creates a conversation with its first message and starts the run |
| `GET /chat/{id}` | The thread, and whether a run is in progress |
| `GET /chat/{id}/passages/{passage_id}` | The text of a passage, with what the answers of the thread quote from it; needs no trace |
| `POST /chat/{id}/send` | Starts a run and streams it; one run at a time |
| `POST /chat/{id}/resume` | Streams the run in progress again, from its start |
| `POST /chat/{id}/stop` | Ends the run; closing the stream does not |
| `POST /chat/{id}/remarks` | Adds a remark to the run in progress |
| `POST /chat/{id}/decline` | Answers no to taking up an unfinished inquiry |

The table `chat_messages` holds one row per message, with the trace of its inquiry. It is written on sending, at each
event of the agent, at most once a second while the answer comes, and at the end. After a restart of the API an inquiry
in progress is shown as interrupted, with what was saved; it does not start again by itself. Deleting a conversation
deletes its messages, never the trace. A conversation without a chat message, left by the former search, is
neither listed nor opened.

Once an inquiry is finished, its references open the path of the passage beside the thread, then the question tree; a term
opens its flow over the page (`frontend/src/components/InquiryPanel.tsx`, shared with `/enquetes/:id`). Below 1,024 px the
sidebar is a drawer; below 1,100 px the panel takes the whole screen.

`src/api/reflection.py` turns the messages of the agent (`claude -p`, stream-json) into the reflection shown in the
thread: the types of the question, then each question with its hypothesis, the calls made for it, what was found and the
verdict. It reads what the agent writes in the trace while it is being written, marked "provisoire" until the server
accepts it: a refused answer disappears and is written again. It sends no text of a passage.
The page nests each sub-question in its question and puts the conclusion after them; the reflection is
folded until the reader opens it, under a line telling what the agent is at.

**The agent behind the chat** (`src/api/agent.py`, `runs.py`, `guard.py`). One process of `claude -p` for each message, whose
only tools are those of the bergson MCP server and the one that opens the dissect skill. A short text,
`src/api/sorting.md`, stays in front of the agent for the whole thread and sorts each message:
- a question about the author's texts or thought opens dissect, once per thread, and gets a full inquiry;
- a word, an image or an idea that the user says is in the texts is searched before the agent agrees or disagrees;
- another thinker, or the author's life: one search, then what the texts say of it, or two short sentences saying that they do not speak of it, with at most one passage named as a lead;
- a request that has nothing to do with the author: a sentence or two, not carried out, no tool;
- thanks, a rewording, a passage to make clearer: a plain reply.

It also tells the agent that the application shows the page recorded in the trace: interrupted right after recording it, the
agent otherwise gave the whole page again at the next message. Tried on 16 messages (brain note exp-sorting-text-of-the-chat).

A thread keeps the text it was opened with: a change of `sorting.md` only reaches new threads. A later message goes as it is
to the same session.
- What the agent says before a call stays in the thread as a part `said`, at its place, apart from the answer.
- A remark is read as soon as the call in progress ends; it is shown as waiting until then.
- A small guard process ends the agent when it is stopped and when the API dies, even killed; the API clears what is left
  when it starts.
- Nothing starts again by itself: after a stop or a failure the page asks whether to take the inquiry up, yes or no.
- One inquiry at a time. The time and the estimated cost are shown under each answer, except when the agent was killed.
- MCP server off, Claude Code absent or signed out, budget or time reached: each has its message on the page.

What remains: sorting the remarks on an inquiry (objection, omission, going deeper), and showing a changed inquiry as a new version.

**Lexical service** (`src/lexicon/`, no MCP, no LLM, no Qdrant). `scripts/build_lexicon.py`, run by `make
build-index`, writes one row per word of the corpus (lemma, form, passage, sentence, position) in
`data/processed/lexicon/` (4.5 MB, 4 s); an index older than the chunks is refused. A word is counted with its
family by a suffix rule (*virtualité* and *virtuellement* with *virtuel*), each lemma apart; an expression is
consecutive lemmas with nothing between. Its passages are **leads**: logged apart in the trace, not quotable
until `read_span` or `search` returns them, with nothing to account for. Lexical calls have their own limit of
40. The agent stays critical of every output: it uses what serves the question and leaves the noise. On *virtuel*: 6 ms, 4,500 characters, 1,500 without leads (the first call takes 0.2 s).

**Which of the two**: the specificities (`lexical_field`, mode `concept`) to explore the field of a notion, since they compare
whole paragraphs; the associations (`cooccurrence`) to examine a link between two words and find the sentences to read. The
interface says so under « Quand s'en servir », in the guide and in the window of a term (`frontend/src/inquiry/tools.ts`).

`cooccurrence` counts by sentence (21,584 hold a word). G2 is computed over the works searched and again within
each work. Nothing is ranked or scored for a term under 10 sentences; a partner (noun, adjective, verb or proper
noun) needs 3 shared sentences and G2 >= 10.8, and is marked fragile under 5. Only the terms asked for are grouped
in families: as a partner of *virtuel*, *réel* has 52 sentences; asked for as a pair, 63, with *réalité*. A pair
where one term is counted in the other (*élan*, *élan vital*) is left out with a warning. The lead is the sentence
where the two words are closest. On *virtuel*: 19 ms, 4,200 characters; a pair 5 ms, 1,800 (*virtuel* and *possible*); four terms 9 ms.

The same script builds the **inventory of expressions** (`src/lexicon/expressions.py`, 901 of them, 0.1 s):
noun + adjective, adjective + noun, noun + *de* + noun with or without an article, with 5 occurrences, G2 >= 10.8 among the pairs of the same
pattern, and a C-value of 5 at least, which removes what lives only inside a longer expression. Each one is linked to
its head and its modifier, a link of form and not of sense. *Vivant*, which spaCy
often reads as a verb (*être vivant*, *corps vivant*), is corrected to the adjective when the index is built. `lexical_field` serves it.

`lexical_field` (`src/lexicon/field.py`) rests on **fastText vectors** (`src/lexicon/vectors.py`), pretrained on general
French. `make build-vectors` downloads the source once (1.3 GB) and keeps the lemmas of the corpus and the 200,000 most
frequent general words: 104 MB in `data/processed/fasttext/`, in 20 s. The matrix is read from disk on demand.
Without it, or with lemmas that have changed, the tool says what to run and the others still work.

- Mode `term`: nearest lemmas (noun, verb or adjective, 3 occurrences or more) to the vector of the word, or to the mean
  for an expression or several terms; the mean of an expression is marked as vague. *Virtuel* gives *réel* 0.64 to
  *invisible* 0.42 over 50 words.
- Mode `concept`: log-odds with the corpus as prior, between the passages that hold the concept (with its family) and the
  others of the same works; z >= 3 and at least 10 passages. `expected` is computed work by work, so a word that
  only belongs to a work's subject shows a smaller gap. The first 60 words are grouped by average linkage (cosine
  distance 0.6, not validated); those beyond `limit` are only named in their group. What rests on one or two passages is flagged.
- On *virtuel*: 1,100 characters and 3 ms for a term, 3,000 and 25 ms for a concept; the first calls take 0.25 s and 0.15 s
  without warm-up, and the process grows by about 135 MB at its peak.

`sort_uses` (`src/lexicon/groups.py`) computes one BGE-M3 **token vector** per occurrence on demand: 60 words of context
on each side, ColBERT head at the pinned revision, mean over the word's sub-tokens (`DenseEmbedder.token_vectors`, on the
model `search` already holds). Then k-means, 2 to 6 groups, the best silhouette kept, fixed seed.

- k-means cuts anything. The same cut on five clouds of the same mean and spread, without groups, gives a landmark: at
  or under it, the tool says the cut is no clearer, and still shows it.
- The groups' link with forms and with works is Cramér's V, corrected for small samples; a warning from 0.4 (not validated).
- `correct_form` subtracts the mean vector of each form (of all, for a form seen under 5 times). The vectors of the last
  term are kept, so asking again with it takes under a second.
- The family is left out by default, unlike the other tools: the groups would follow the lemma (26 of the 27
  *virtualité(s)* together).
- Over 500 occurrences, 500 spread evenly over the text are compared, and the answer says so.
- The call holds the engine lock: a `search` waits for it. It never
  loads a second model.

| Term | Occurrences | Groups | Silhouette / without groups | Time | Characters |
|---|---|---|---|---|---|
| *virtuel* | 133 | 97, 36 (singular, plural) | 0.140 / 0.079 | 9 s | 2,500 |
| the same, corrected | 133 | 41, 37, 28, 27 | 0.052 / 0.056 | 0.3 s | 4,000 |
| *possible* in MM, EC, PM | 313 | 206, 107 | 0.103 / 0.096 | 15 s | 2,400 |
| the same, corrected | 313 | 204, 109 | 0.070 / 0.074 | 0.6 s | 2,300 |
| *durée* | 685, 500 compared | 257, 243 | 0.042 / 0.041 | 23 s | 2,300 |

All models loaded, the process holds 5.3 GB of GPU memory, no more after these calls than before.

**Connect Claude Code** (index built): `make mcp`, then approve the `bergson` server when Claude Code asks, in this
project; `.mcp.json` points to `http://127.0.0.1:8200/mcp`. If the server is off, its tools are missing.

- `make mcp` (`scripts/serve_mcp.py`) starts Qdrant, then one server in the background for all sessions, and
  returns once a search has answered (about 20 s). Run it again after a code change or `make build-index`: it
  replaces the server it started before. `make mcp-stop` ends it. Neither touches a program that holds the port
  without having been started this way. Log and pid: `data/mcp/`, gitignored.
- The server holds 6.3 GB at rest, 7.5 GB at most during `sort_uses`, out of 16: one copy per session would not fit.
- Searches pass one at a time: with two clients at once, 2.3 s and 5.7 s instead of about 2 s each;
  `uses_by_work` answers meanwhile.

Over stdio, without `make mcp`: `claude mcp add bergson -- uv run --directory /path/to/bergson-rag --group mcp
python -m src.mcp_server.main`. In the server command, add `--log calls.jsonl` to append one JSON line per tool call: tool, arguments, passage ids returned,
time taken, and over HTTP the client's `X-Run-Id` header (used by spike S11). Failed calls are not logged.

**Check it without an LLM**: `uv run --group mcp python -m eval.scripts.check_mcp` compares its rankings
with direct engine calls over both transports.

**Measured on 2026-12-07** (M1 Pro, 16 GB):

- rankings identical to the engine on 8 questions, over stdio and HTTP;
- `search` takes 2.8 s (median), 4.1 s at most;
- Claude Code calls both tools, cites only returned ids and quotes verbatim. This was seen on two questions
  and one reading request: it shows that the connection works, not how good answers are in general.

OpenCode, the second client, is not tested yet. It will run a local model, once suitable hardware is
available (spike S8).

## Installation by a reader

`uv run bergson.py installer`, `lancer`, `arreter`: the same on Windows, macOS (Apple chip) and Linux, without Docker, git,
make or Node. Everything is in `installation/`.

- **`bergson.py`** uses the standard library only and has its own header for `uv`: the checks (system, disk, memory, Claude
  Code present and signed in, Visual C++ on Windows) come before any download. It then installs the libraries in
  `installation/env` and hands over to `scripts/prepare_installation.py`.
- **`scripts/prepare_installation.py`** downloads the archive of the texts, Qdrant and the two models, checks the SHA-256 of
  the first two, pinned in `pyproject.toml`, restores the index, and times real searches. Steps already done are skipped.
- **The archive** (128 MB) holds the Qdrant snapshot, the chunks, the lexicon, the word vectors with their license
  (CC BY-SA 3.0), the built page and the licences of what it bundles (`page/licences.md`, written by Vite). `uv run --group mcp python -m scripts.make_archive` makes it from the development index,
  which it only reads: the points are copied to a Qdrant of its own and compared one by one. Make it again when the texts,
  the ingestion, a model or the page changes, then paste the lines it prints in `pyproject.toml`.
- **`lancer`** starts three programs that outlive the terminal, on 127.0.0.1 only: Qdrant and the MCP server on free ports,
  the API on 8765, or on a free port if that one is taken. The API serves the page (`BERGSON_PAGE`), so there is one address
  and no CORS; it answers only to the names `127.0.0.1` and `localhost`. `arreter` ends only what `lancer` started: a process
  is known by its pid and its start time.
- **An inquiry never outlives the tool** (`src/api/guard.py`). The guard holds one end of a pipe and ends Claude Code when the
  API is gone. If the guard itself is killed, Windows ends everything (a job object); on macOS and Linux the next start
  of the API does.
- **`scripts/try_installation.py`** plays a whole inquiry with the real search and `tests/fake_claude.py`, kills the page in the
  middle of another, takes the port. `.github/workflows/installation.yml` runs it on Windows and Linux.

## Known limitations

- **Slow first MCP search**: 10 to 14 s, while the models load. Over stdio, each client session loads them
  again.

- **No search over HTTP.** Only the MCP server searches; the HTTP `/v1` of phase 3 would add it.
- **Configuration is scattered** across module constants and environment variables. `QDRANT_URL` is
  hard-coded in `scripts/build_index.py`.

- **Display of an inquiry.** Traces older than format 2 hold no final page, no verdict and no answer of the lexical
  tools: the display says so and shows less. The flow of a term needs some 1,190 px and scrolls sideways below that.

Positive point: the business functions (search, rerank, neighbors) can already be called without
FastAPI.

## To implement

- **Fronts** (decided on 2026-12-17). One retrieval service, two thin fronts that call the same functions: MCP for
  agents (Claude Code, and the app's agent backend), HTTP `/v1` for the interface. The API generates nothing: the
  interface calls the API, which starts the agent backend, which uses MCP. The agent writes its trace (graph and
  question tree of each question) through one MCP tool, the only one that writes; the server checks each quote word
  for word against its passage before storing it, and the API shows it.
- **Phase 3, retrieval service.**
  - A package with no FastAPI and no conversation SQLite.
  - It is the only process that writes the index.
  - Local HTTP API: `/v1/search`, `/v1/read_span`, `/v1/neighbors`, `/v1/works`.
  - The existing API delegates to it, so the interface does not change.
  - Configuration centralised in one file.
- **Phase 4, MCP server.**
  - Start from the trial server, which has the trace tool and the four harness tools, chosen by the agent by need
    (decided on 2026-12-18; `uses_by_work`, `cooccurrence`, `lexical_field` and `sort_uses`, all served). An expression such as *élan vital* counts as one term. They return
    leads, quotable only once read; no `list_works`. `neighbors` over a
    graph of the whole corpus has no object since 2026-12-17 (relations are extracted only at query time).
  - Stdio first; Claude Code is the primary client.
  - Metrics computed on the JSON traces, which hold every call; no SQLite table (decided on 2026-12-28).
- **Reuse for other corpora** (long-term goal, confirmed on 2026-12-28; Bergson becomes one corpus among others). V1 ships with
  its own engine; before it, at most a refactoring of some bricks. The code stays in this repository.
  - One configuration per corpus: language, linguistic tools, segmentation rules, reference format,
    retrieval parameters to recalibrate.
  - In place: `src/corpora/<id>.toml`, read by `src/corpus.py`, gives the MCP texts their author, language,
    citation author and example passage id; the server is named after the corpus. The dissect skill names no
    author either.
  - Still for Bergson or French only: the Qdrant collection name, the work table (`src/works.py`), the ingestion,
    the lexical index and its vectors.
  - Every traced call records the corpus it searched.
- **Phase 8, interface (low priority).**
  - Sidebar and home page redone: built and approved by the user on 2026-12-29. Sidebar in water green: a stronger ground for the
    name and « Nouvelle conversation », pages as buttons, titles grouped by period, the current conversation joined to the
    page. Home page (`frontend/src/home/`) with Bergson in 1878 drawn in 120 x 85 squares on a canvas; on leaving, a quake
    turns him into the mature portrait, which shrinks into the logo while the page tears over the next one (2.5 s in all, the
    tear starting before the quake ends; a second click skips the quake, nothing moves with reduced animations). The mature portrait alone in the logo and the tab icon.
    Only the drawings are in the repository, not the photographs (Pierre Petit, 1878; Henri Manuel, Library of Congress).
  - `GET /works` replaces `lib/works.ts`.
  - Display spans and the channel each result comes from.
  - Display of an inquiry: built, read and approved by the user on C09. Left: map of `sort_uses`, tree of the groups of
    `lexical_field`.
  - Chat on assistant-ui (decided on 2026-12-25): the thread, its storage, its side panel and Claude Code
    behind it are built (see the chat above); versions of an inquiry remain. One thread without a mode to choose: the agent sorts
    each message, answers directly or opens an inquiry, asks when a message is ambiguous, and takes follow-ups; an
    inquiry that changes is shown as a complete new version, the old one staying as it was.
  - Generation through a backend interface with two adapters, OpenCode (HTTP API and SDK), to build, and
    Claude Code (`claude -p`, streamed JSON), in place: provider choice, streaming, citations; permissions limited
    to the Bergson MCP tools.

## Open questions

Is ChatGPT a client worth supporting (it likely needs an HTTPS tunnel)? Which local model
fits behind OpenCode on the planned Mac mini with 48 GB? Should the SQLite history be migrated to the new ids or reset?
Can MCP Apps widgets run with a Python host (optional)?
