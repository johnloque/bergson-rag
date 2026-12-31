# Generation

Status as of 2026-12-28. Derived from `brain/wiki/generation/`; the memory is the source of truth.

## Direction

Answers, chunk explanations and syntheses come from an agent with its own harness, using the MCP tools.
The repository holds no LLM code: the retrieval service stays LLM-free.

- **App users** pick one of two backends, behind a single interface (decided on 2026-12-03):
  - **OpenCode**, run as a headless server, routes to a local model or a cloud provider (table below);
  - **Claude Code**, the user's own installed and logged-in copy, run headless (`claude -p`, streamed
    JSON). The app never handles credentials. Claude Code is called next to OpenCode, never through
    it: only Anthropic's own client may use a Claude subscription.
- **Claude Code** can also connect directly to the MCP server, without the app.

Conditions:

- the provider is chosen explicitly and shown in the interface, never switched silently (the v0 code
  fell back to the hosted Mistral API without asking);
- both backends only get the Bergson MCP tools: no shell, no file edits;
- answers go through the same judge-free citation checks, whatever the model.

## In place

Claude Code can answer through the trial MCP server on its own, or from the chat of the app, for the owner's personal use
(built on 2026-12-25, see `architecture.md`). The app runs `claude -p` with the Bergson MCP tools only, shows the engine and
the model, caps the budget and the time of each message, and never replaces one engine by another. First real sessions, on
Opus 5.6: C09 in 282 s for 1.72 $, one answer refused by the server for an inexact quotation then corrected; a follow-up
answered from memory for 0.07 $; a remark read during the inquiry. The OpenCode backend is not built.

Since 2026-12-27 a short text, `src/api/sorting.md`, tells the agent how much work each message calls for; it opens dissect
itself for a real question. On one session per message: a request off the subject gets a sentence or two (33 to 48 words, where
it had up to 384), another thinker or the author's life at most two short sentences when the texts do not speak of it, and a
real question still gets its full inquiry (brain note exp-sorting-text-of-the-chat). The counterpart: a real question put
casually costs more, 0.74 $ instead of 0.18 $ on the melting sugar.

The v0 in-repo
pipeline was removed on 2026-12-04: generation through Ollama via LiteLLM with its hosted-API fallback,
the chunk judge, the faithfulness judge, the prompts, the matching API routes, interface screens, Make
targets and Compose service. A local model returns only through OpenCode.

Kept from the v0 code:

- **Deterministic citation guardrails** (`src/generation/guardrail.py`): the cited chunk id must
  exist, no fabricated title, no title/year mismatch. They form the basis of judge-free citation
  checks (see `evaluation.md`).

Answer method, as of v4 (2026-12-17; v5 to v7 below): `.claude/skills/dissect/SKILL.md`; v3, measured by S11 (one rule on images was added after the run), is frozen in
`eval/harness/dissect_v3.md` as the point of comparison. It names no author and calls only the corpus tools the
agent has. Beside `search`, four tools are served (decided on 2026-12-18, see `architecture.md`): the type
of each question tells the agent which of `uses_by_work`, `cooccurrence`, `lexical_field` and `sort_uses` helps.
`lexical_field` returns words only. The others return leads: not quotable until read, nothing to account for, and a limit of 40 calls apart from the searches. To follow a notion across
works, the default order is `lexical_field`, `uses_by_work`, `sort_uses` if needed, then `search` work by work. Steps: type the question (nine types, brain note dec-query-typology-graph), open the trace with
`write_trace`, search the question as typed, frame it, unfold the skeleton one level at a time (each
`search` carries the trace_id and up to four queries, each with the question it serves; a
passage whose text an earlier call of the trace gave comes back without it, `text_in` naming that call, and
`read_span` gives it again if it is no longer in context), extract at reading the relations the passages
state under an explicit cue, write the agent's moves signed as interpretation, one `write_trace` per
level, every returned passage used or set aside with a reason, at least one counter-check written
against the answer that forms, natural stop or 40 searches, then
the answer from the trace: ranked passages first, then problem, the author's reasons with verbatim
quotes, tensions and what the counter-check found, silences and inferences marked as such. The reading
rules of v3 stay, plus one: a distinction the question names may be the commentators' and not the
author's. First run: C01, 7 calls, natural stop, every write accepted at first try. Second run, in an
isolated session with the harness tools: 10 searches, the three passages missed the first time cited, but
`lexical_field` and `sort_uses` not called, and a search of four queries cut to a preview by Claude Code
(fixed since). After it, on 2026-12-21: `sort_uses` is to be run before a move states that a word has several
uses, and the server checks one question per work (type 4), a passage read in each of these works, no question left
open at a natural stop, and five passages at most per reason to set aside.
These checks held on their first real runs, the comparison with v3 (2026-12-21, three questions, blind reading by
the user, rule in `eval/harness/comparison_plan.md`, runner `eval/scripts/run_harness.py`): undecided on the
answers (one clear preference for v4, one slight for v3, one tie); v4 is kept for its trace and its coverage (47
passages cited against 28), at 2.4 times the cost. `lexical_field` was never called.

**Dissect v5** (2026-12-21, brain note dec-more-philosophical-dissect) replaced v4;
v4 is frozen in `eval/harness/dissect_v4.md`. What changes:

- before reading, the agent notes with each question what it expects and what would deny it (`expects`); after each
  level, a report of astonishment (move `astonishment`) says what surprised it and what becomes of the questions;
- the tree starts from the problem, in general philosophical questions; questions per work come below;
- `lexical_field` from a term is the way into the corpus, through the everyday synonyms of the question's words; from a
  concept, it characterises the author's actual use by the words around it. `sort_uses` then tells uses apart;
- a query is never a sentence remembered from the texts; the author's writing is attended to on every question;
- the answer is carried by a thesis: problem, decisive distinction, consequences, difficulty left, with two or three
  quotes analysed.

Blind test against v4 (`eval/harness/comparison_plan_v5.md`, C07 and C05): v5 slightly preferred on both, for the way it
states the problem, at a similar or lower cost. `lexical_field` is called in both modes; what it brings is not established.

**Dissect v6** (2026-12-24, brain note dec-reports-on-the-texts-not-on-the-agent) is v5 reworded, frozen in `eval/harness/dissect_v6.md`.
v5 is frozen in `eval/harness/dissect_v5.md`. Since 2026-12-22 the API refused v5 on Opus 5.5 as a request for the model's own
reasoning. Everything written in the trace now bears on the texts: a `hypothesis` with each question instead of `expects`,
and a report of what is astonishing in the passages in the light of the hypotheses, not of what surprised the agent. Its
sessions start on Opus 5.5 and 5.6; one whole session was run, on Opus 5.6 (C09, 2026-12-24), without a refusal. Its
reports opened two questions, judged legitimate by the user; none was reworded.

**Dissect v7** (2026-12-24, brain note dec-trace-format) is v6 with a complete trace, frozen in `eval/harness/dissect_v7.md`, described in
[architecture.md](architecture.md). The agent gives a verdict on each hypothesis, names the words and leads a query or a
question starts from, takes up the settled children in the answer of their parent, and records its page before giving it.
Tried on two short capped sessions on Opus 5.6 (0.53 $ and 0.48 $) and on the first call on Opus 5.5: no refusal. One
whole session on Opus 5.6 (C09, 184 s, 1.36 $): a verdict on each of its 11 questions, the page recorded, no child left
out, but no link declared. The server has since noted by itself the words a query says again, and the terms already looked into
(`repeated_words`, `repeated_terms`).

**Dissect v8** (2026-12-26, brain note dec-every-sub-question-says-what-it-starts-from) is v7 where every
question below the first starts from one thing already in the inquiry, a passage, a tool result or a conclusion, and names it
(trace format 3). Tried on two questions (2.27 $, no refusal): answers slightly
preferred to those of v7 in a blind reading, but nearly the same questions asked (brain note exp-dissect-v8-against-v7). In one of the two sessions the agent recorded only
the first two paragraphs of its page; the server now refuses such a page (see [architecture.md](architecture.md)). Frozen in `eval/harness/dissect_v8.md`.

**Dissect v9** (2026-12-27, brain note task-make-the-questions-of-the-tree-follow-from-one-ano) was tried and not kept:
v8 where, when the starting point of a question allows two readings, the question asks what separates them and its
hypothesis sets them against each other, each with its support, then says what would decide. Otherwise the hypothesis stays
a single claim. Nothing changes in the trace: the hypothesis is a text, and `confirmed` means that the first reading holds.
`run_harness.py report --reveal` finds these hypotheses and checks that each reading had a support already read. On C06 and C09 (4.46 $ with one v8 session)
the user, reading blind, slightly preferred v8 both times; the questions hardly changed, and only two hypotheses in 17 had two
readings, one of them false (brain note exp-dissect-v9-against-v8). Frozen in `eval/harness/dissect_v9.md`.

**Dissect v10** (2026-12-27, brain note exp-dissect-v10-against-v8) was tried and not kept: v8 where each question says, before
any call, what its answer decides for the one above it, in two possible outcomes, and where the answer above says which one the
texts bear out. On C09 and C06 (2.98 $) the answers are as good, the user prefers the v8 tree once and the v10 tree once, blind, and finds the
outcomes artificial: they are not contraries, and what is drawn from them does not follow. Frozen in `eval/harness/dissect_v10.md`; v8 is the skill in use.
`run_harness.py trees` sets two trees side by side, blind, questions alone.

## Providers (proposed, terms as of 2026-12-03)

| Offer | Through OpenCode | Basis |
|---|---|---|
| Local models (Ollama, LM Studio) | Yes | No third-party terms |
| Any provider with an API key | Yes | Pay-per-use API |
| OpenCode Go, Zen | Yes | OpenCode's own plans |
| ChatGPT Plus/Pro | Yes | OpenAI "Sign in with ChatGPT", OpenCode is a partner; weekly cap per app |
| GitHub Copilot Pro, Pro+, Business, Enterprise | Yes | Official GitHub support (January 2026) |
| Z.ai GLM Coding Plan, Kimi Code | Yes | OpenCode listed among supported tools |
| Claude Pro/Max | **No** | Plan login reserved to Claude Code and Claude.ai |
| Google AI Pro/Ultra (Antigravity, Gemini OAuth) | **No** | Accounts disabled for third-party use; use an AI Studio key |
| MiniMax, Mistral Le Chat Pro | Unchecked | A Mistral API key works |

Terms change often: recheck them before each release of the interface.

**Claude subscribers** use Claude Code with the Bergson MCP server: Claude Code is part of the Pro
plan, and its headless mode (`claude -p`) and the Agent SDK draw from the plan's limits.

- **Personal use**: the app may call Claude Code with its owner's own plan login.
- **App distributed to others**: Anthropic does not allow third-party products to offer claude.ai
  login unless approved; other users need an API key, or use Claude Code directly. An app that only
  invokes each user's own Claude Code install is neither named nor barred by Anthropic's text (read again on
  2026-12-27). This is the setup kept for v1.

Claude models stay reachable through OpenCode with an Anthropic API key, a GitHub Copilot plan (which
includes Claude models) or OpenCode Zen credits; only the Claude Pro/Max login is excluded.

## Known limitations

- **Small local models handle the tool loop poorly**: the v0 7B model followed formats it was shown,
  not told, and never cited sentence by sentence. Which local model is good enough is unmeasured; the test
  waits for a Mac mini with 48 GB.

- **The API may refuse a skill for its wording**: v3 to v5 were refused on Opus 5.5 from 2026-12-22. v6 ran one
  whole session on Opus 5.6, v7 one and two short ones; on Opus 5.5 both were only probed up to their first tool call.
- **Declared links may be missing**: the server checks the words and leads that the agent says it takes up, it cannot see
  those left undeclared. On C09, v7 declared none. Words said again, inflected forms included, are noted by the server; a word
  turned into another (*conventionnel*, then *convention*), or the lead a question starts from, is lost if the agent does not name it.
- **Some questions of the tree follow loosely** from the one above them. Three wordings of the skill (v8, v9, v10) did not clearly
  change it; accepted for now, the answers being judged very good (brain note lim-some-questions-of-the-tree-follow-loosely).
  To be said at publication: the tree is the path the agent followed, not the plan of a demonstration
  (brain note dec-publish-the-code-for-each-to-install).
- **A starting point may be found afterwards**: v8 makes every sub-question name what it starts from, and the server checks
  that it exists and is older, not that it gave rise to the question. Before v8, on the 20 traces of 2026-12-26, 119 of 140 name no reading they were
  born of, and they often seem to know their answer. One query said a sentence of the texts nearly word for word before any
  call had returned it. Below the first level, 33 of 60 were searched before their parent question, 30 of them questions
  about one work (dec-every-sub-question-says-what-it-starts-from).
- **The page is written twice**: once in the trace, once for the user, who might get a different text. The runner compares
  the two; the server cannot. Both trials gave the same text.

- **A killed agent leaves no cost**: Claude Code reports it only when it ends by itself, so the page shows none.
- **Not tried with a real model in the chat**: taking up an inquiry after a stop or a failure, an inquiry finished after a
  remark, the budget and time limits.

## To implement

- Agent harness (phase 7, started on 2026-12-17). Queries get one of nine types: locate (a passage, a work or a
  bibliographic fact), define, qualify a notion, follow a notion across works, relate two notions, follow an image,
  reconstruct a problem, confront another author, transpose. A graph of dependencies between types gives the skeleton
  of the question tree, which sets the depth of the loop and the budget; it opens a type only when the sub-question
  needs it, never unfolds a type twice on one path, and the readings may reshape the tree. Only locating runs
  without a loop. Trees of the ten S9 questions were unfolded on paper with proposed budgets for the user's
  judgement (`eval/harness/typology_trees.md`); the user judged them very relevant. In the beta the tree is built
  level by level, each level steered by the calls of the previous one, until a natural stop (no new cited passage,
  no new question) or a hard limit of 40 searches, one per query (a `search` takes up to four); a counter-check can be inserted in any node, at least one per tree.
  Tree structures, calls and a one-click satisfaction signal are kept, to plan production: an a priori tree pruned
  by the agent under a budget of about 20 calls (decided on 2026-12-17). The trace is in place (decided on
  2026-12-17, see `architecture.md`): the agent writes, through `write_trace`, the question tree rooted in the
  user's question, the relations the passages state (each quote checked against a passage a traced call
  returned) and the findings drawn from them, signed as interpretation; the server logs the calls itself. Dissect runs
  this loop (above).
- Provenance of the sub-questions (decided on 2026-12-26, in place since v8 and trace format 3): each one shows what it starts from, a passage, a tool
  result without passage, or a partial conclusion of the agent. The
  server can check that the source exists and is older than the question, not that it gave rise to it.
- The display of the inquiry is built (`/enquetes/:id`, see `architecture.md`): the user's unaided reading of C09
  remains. Then charts of the lexical tools.
- Discussing an answer with the agent (method settled; the chat sends the message to the same session; the sorting of remarks and the
  versions below are not coded). The agent sorts each message on an inquiry already
  made. An explanation, a justification or a rewording is answered from the trace. An objection sends it back to the
  passages: it holds its position with a quote, or corrects itself. An ambiguous message gets a request for clarification.
  A trace once shown never changes: when the tree, a verdict or the answer changes, a complete new version is made, which
  names the message that caused it and marks what is taken over, revised or new. Needs a change of the skill and of the
  trace.
- Spike S8: OpenCode headless with the MCP server (`claude -p` is in place), one local model and one cloud
  provider; tool calls, cited ids, latency, a common streaming format.
- Phase 4: the full MCP server, from the trial one.
- Answer method (decided on 2026-12-04): the dissect skill above, read by Claude Code and OpenCode,
  invoked explicitly by the app (`/dissect`, `@dissect`). An OpenCode
  agent only restricts tools to the MCP server. S8 checks triggering through OpenCode's server.
- Spike S11 (done 2026-12-11, see the experiment note for figures): the skill passes (nDCG@10 0.752 to
  about 0.84, recall 36/36), but one decomposition step does as well as iterating; the skill was cut to one
  pass of sub-questions (variant E, same scores as D; D now runs the first skill, eval/s11/dissect_v1.md).
  These figures rest on the judgments of that time, where about three passages in four of A were unjudged. With the
  judgments of 2026-12-14, A gets 0.840 and the agent's variants 0.73 to 0.80, but 32 to 50 % of the passages they
  cite were never judged and count as irrelevant (rescored on 2026-12-28). On judged passages alone the agent's
  variants with sub-questions (C to G) reach 0.83 to 0.84, level with A. The gain is therefore not established, nor
  refuted: that needs grades for the passages only the agent cites.
  Writing the answer pulled E's ranking toward the order of its argument; ranking by relevance before the
  answer (variant G, the skill at that time) brings it back to C's level.
  Original plan (2026-12-09): on the 40 questions, the raw question against one restatement, one
  decomposition, and the skill iterating up to 8 searches. Recall@10 and work coverage on the 10 passages the
  agent would cite, so that searching more does not win by itself; the union of what it saw is reported too.
  The draft exists; threshold agreed: the skill gains at least 2 items of recall@10 over the raw
  question, losing at most 1 elsewhere. Declared bias: the draft's triage table
  matches the question types, as it was written after seeing the questions. Every run logs the list of
  MCP tools, since the skill's behaviour depends on it; the path to each passage shows what each move
  brought.
  - Runner: `uv run --group eval --group mcp python -m eval.scripts.run_s11 run`, then `report`
    (`--partial` while a run is in progress). A calls `search` directly; B, C and D are fresh
    `claude -p` sessions (Sonnet 5.5) started from an empty folder outside the repo, with no built-in
    tools and only the bergson MCP server, so the agent cannot read the expected passages. D gets a copy
    of the skill and starts with `/dissect`. Transcripts go to `data/s11/` (not versioned); the run
    resumes where it stopped.
  - The replay already finds 35 of the 36 answerable questions in the top 10, so A leaves at most one
    item of recall@10 to gain. Threshold revised on 2026-12-10: +0.05 nDCG@10, or the share of expected
    passages found improved on 2 more questions than worsened, with at most 1 question lost on recall@10.
- Phase 8 (low priority): the OpenCode adapter next to the Claude Code one, behind one backend interface, and the
  choice of the provider in the interface.
- Installation by someone else: one path passes on Windows, Linux and a Mac with a stand-in for Claude (`architecture.md`,
  « Installation by a reader »), with `bergson.py` (named `outil.py` until 2026-12-29). To do: publish
  the archive textes-3, tried on a Mac only; a real inquiry through it, two or three first readers. Without a graphics card a search takes
  11 s on an M1 Pro, 20 to 32 s on GitHub's machines.

## Open questions

Which local model runs the tool loop acceptably on the available hardware? Validation of the provider
list above.
