# Generation

Status as of 2026-12-09. Derived from `brain/wiki/generation/`; the memory is the source of truth.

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

Claude Code can already answer through the trial MCP server (see `architecture.md`). The app backends are
not built. The v0 in-repo
pipeline was removed on 2026-12-04: generation through Ollama via LiteLLM with its hosted-API fallback,
the chunk judge, the faithfulness judge, the prompts, the matching API routes, interface screens, Make
targets and Compose service. A local model returns only through OpenCode.

Kept from the v0 code:

- **Deterministic citation guardrails** (`src/generation/guardrail.py`): the cited chunk id must
  exist, no fabricated title, no title/year mismatch. They form the basis of judge-free citation
  checks (see `evaluation.md`).

Draft answer method (2026-12-09, not yet run): `.claude/skills/dissect/SKILL.md`. It calls only the
Bergson tools the agent actually has: the skill says when a kind of tool helps, each tool's description
says how, so later tools (lookup_terms, word grouping, graph) need no rewrite; today that means `search`
and `read_span` only. Steps: triage with a search budget (8 at most), the raw question first, framing
(problem, rejected framings, background, terms, history of each notion), one move per query, a stop
rule that admits when the corpus is silent, at most 10 ranked passages, then the answer. Reading rules
from the history of philosophy: who speaks, place in the argument, notions read in order of publication,
implicit interlocutors given as context and never as evidence, no anachronism, tensions stated. The
answer ends with the ranked passage ids and the path that led to each one (which query, which notion).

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
  invokes each user's own Claude Code install is not addressed by Anthropic's text. This is the chosen
  setup: the Claude Code backend is enabled in a distributed release only once Anthropic approves.

Claude models stay reachable through OpenCode with an Anthropic API key, a GitHub Copilot plan (which
includes Claude models) or OpenCode Zen credits; only the Claude Pro/Max login is excluded.

## Known limitations

- **Small local models handle the tool loop poorly**: the v0 7B model followed formats it was shown,
  not told, and never cited sentence by sentence. Which local model is good enough is unmeasured; the test
  waits for a Mac mini with 48 GB.

## To implement

- Spike S8: OpenCode headless and `claude -p` with the MCP server, one local model and one cloud
  provider; tool calls, cited ids, latency, a common streaming format.
- Phase 4: the full MCP server, from the trial one.
- Answer method (decided on 2026-12-04): the dissect skill above, read by Claude Code and OpenCode,
  invoked explicitly by the app (`/dissect`, `@dissect`); the draft awaits the user's review. An OpenCode
  agent only restricts tools to the MCP server. S8 checks triggering through OpenCode's server.
- Spike S11 (planned 2026-12-09): on the 40 questions, the raw question against one restatement, one
  decomposition, and the skill iterating up to 8 searches. Recall@10 and work coverage on the 10 passages the
  agent would cite, so that searching more does not win by itself; the union of what it saw is reported too.
  The draft exists; threshold agreed: the skill gains at least 2 items of recall@10 over the raw
  question, losing at most 1 elsewhere. Declared bias: the draft's triage table
  matches the question types, as it was written after seeing the questions. Every run logs the list of
  MCP tools, since the skill's behaviour depends on it; the path to each passage shows what each move
  brought.
- Phase 8 (low priority): a backend interface with two adapters (OpenCode, Claude Code); provider
  choice, streaming, citations in the interface.
- Ask Anthropic for written approval of the Claude Code backend before any distribution.

## Open questions

Does the dissect skill beat the raw question (S11)? Which local model runs the tool loop acceptably on the available hardware? Validation of the provider
list above. Will Anthropic approve the Claude Code backend for a distributed app?
