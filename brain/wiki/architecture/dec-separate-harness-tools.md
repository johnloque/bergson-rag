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

## Agreed on 2026-12-18, before the code

- Code in `src/lexicon/` (no MCP, no LLM, no Qdrant); the MCP server only validates, traces and shapes. `scripts/build_lexicon.py` prepares one row per word (lemma, form, passage, sentence, position) at ingestion; counts and G2 are computed on demand. An index older than the chunks is refused.
- A word is counted with its family by a suffix rule (-té and -ment to the adjective, short list of exceptions), each lemma counted apart; `family=false` undoes it. Only the term asked for is grouped, never its partners: in S9 merging réalité into réel raised virtuel-réel from 52 to 60 sentences. fastText cannot replace the exceptions (qualité-quel 0.29, actualité-actuel 0.28).
- `cooccurrence`: no ranking under 10 sentences; a partner needs 3 shared sentences and G2 >= 10.8, and is marked fragile under 5.
- `lexical_field(terms, mode, limit)`: neighbours need 3 occurrences; the concept is counted with its family; one total per word; no leads, since it returns words; words of one or two passages are flagged; the fastText matrix is prepared by scripts/build_vectors.py and read from disk.
- `sort_uses` is served with no validation step: correction by form as an option, and the agent judges whether groups are clear; their absence is a signal (dec-token-vectors-sort-the-uses-of-a-term).
- `sort_uses(term, work_ids, correct_form, family)`, agreed on 2026-12-18 before its code: one term per call; family left out by default, unlike the other tools, since groups then follow the lemma; 500 occurrences at most, spread evenly over the text; under 20, contexts only; the silhouette is shown beside that of the same cut on a cloud without groups, and a cut no clearer is said to be so but still shown (hiding it would have hidden the four groups of virtuel); with a remote model, an error, never a second model.
- These calls do not count in the 40 searches; they have their own limit of 40 (dec-trace-format).

## What uses_by_work is for (user, 2026-12-18)

It tells which works to open, hence which branches of a type 4 tree; finding the passages is the work of `search`. Do not judge it, nor tune its leads, on the rank of known passages. On C01 the tree had no branch for Les Deux Sources, Durée et simultanéité or L'Énergie spirituelle, where virtuel occurs 33, 32 and 21 times.

- It counts a word, not a notion. `lexical_field` before it helps when a notion is there without its word, in part: its words are akin, not equivalent; frequent ones (réel) are everywhere; the concept entry starts from passages that hold the word.
- Whether one word has one sense across works is for `sort_uses` and reading.

## The agent stays critical (user, 2026-12-18)

For every tool, the agent keeps its own reasoning: it uses what seems useful to the question and leaves aside what is noise. So tools show what lets it judge (counts, forms, expected values, warnings) and never present a score as a conclusion. Words and leads left aside need no reason; passages returned whole keep the rule of dec-trace-format.

Added the same day: critical does not mean only trusting or rejecting what a tool brings back, passage or figure. The agent questions it, is surprised by it, uses it to steer its next questions, and settles afterwards what it was worth.
