---
id: dec-separate-harness-tools
type: decision
title: Four separate harness tools over MCP, leads apart from passages read
summary: uses_by_work, lexical_field, cooccurrence and sort_uses, one question each; what they return are leads,
  quotable only once read.
status: active
created: 2026-12-18
updated: 2026-12-18
decided_on: 2026-12-18
verified: checked
verified_on: 2026-12-18
entities:
- brick-mcp-server
- brick-generation-harness
sources:
- src-user-direction-on-the-harness-tools
rejected_options:
- one `survey` tool for all lexical signals (it chooses for the agent, adds noise and hides which signal served)
- a separate `lookup_terms` (same fastText computation as `lexical_field` from a term)
- HTTP API or CLI as the agent's front (the cost lies in passage texts and search time, not in the protocol; a CLI needs a shell)
- programmatic tool calling as the base (Claude API only, and filtering by script sets passages aside unread)
---

## Context

On C01, seven searches returned about 153,000 characters of passages, 19 % of them repeats, in 23 s; the definitions of the three served tools weigh about 9,000 characters.

## Choice

MCP stays the agent's front, over one Python service (dec-api-and-mcp-fronts). Beside `search`, `read_span` and `write_trace`, one tool per question, in the user's words:

| Tool | Question | What it alone gives |
|---|---|---|
| `uses_by_work` | In which works does the author use this term? | spread by work (occurrences, rate per 10,000 words), forms counted, passages |
| `lexical_field`, from a term | Which words of the corpus are semantically akin to this term? | neighbours by fastText, for a word absent from the corpus too |
| `lexical_field`, from a concept | Which fields form around this concept? | words over-represented in its passages, grouped by kinship |
| `cooccurrence` | With which words is this term significantly associated, and in which sub-corpus? | strength of the link (G2) by sub-corpus, sentences |
| `sort_uses` | What are the different types of use of this term? | groups of occurrences, unnamed |

- `lexical_field` gives one total count per word, to prune neighbours, and nothing by work: where a word occurs belongs to `uses_by_work`. It marks the author's Termes once they are computed, and does not wait for them.
- These tools return **leads**: passage ids with short extracts, logged in the trace. The rule "used or set aside with a reason" (dec-trace-format) holds only for passages returned whole by `search` or opened with `read_span`; a passage is quoted only once read that way.
- No `list_works`: the works are in the description of `search`.

## Consequences

Gaps between these questions and the prototypes, seen on 2026-12-18:

- `uses_by_work`: the S9 prototype counts passages in its pool of 118 only; the tool must cover the corpus and give rates.
- `lexical_field` has two entries, as in S10: from a term, its fastText neighbours (general French); from a concept, the words over-represented in its passages, grouped by fastText kinship. The user recalled on 2026-12-18 that both belong to this tool. `cooccurrence` works by sentence and gives words or pairs with their score.
- `cooccurrence`: G2 is computed over the whole corpus, with a mere split of joint sentences by work; the sub-corpus question needs G2 within each work.
- `sort_uses`: groups come unnamed, always two at least; tested on one word.
- Multi-word terms: an expression is one term for `uses_by_work`, `cooccurrence` and `sort_uses` (consecutive lemmas); `lexical_field` from a concept brings expressions out once their inventory is built.
