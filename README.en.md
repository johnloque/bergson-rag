# Bergson-RAG

*[En français, avec la notice d'installation](README.md)*

Ask questions about eight books by Henri Bergson, and check every answer against the text.

An agent, the reader's own Claude Code, splits a question into smaller ones, searches the books, reads passages and writes an
answer that quotes them. Each quote opens in its passage, and a tree shows the path followed: hypotheses, searches, passages
kept or set aside. The books, the page and the installation guide are in French.

## How it works

- **A retrieval service without any LLM**, running locally: hybrid search (BGE-M3 dense vectors, BM25, reciprocal rank fusion,
  cross-encoder reranking) over 2,164 passages in Qdrant, and lexical tools (uses by work, cooccurrences, lexical field,
  uses sorted by context).
- **MCP between the two**: the service exposes seven tools, one of which records the agent's trace of the inquiry.
- **Generation by the agent**: Claude Code, run by the local API on each reader's own subscription. The project holds no key and
  no account.
- **A web page** in React: the conversation, the passages, the tree of questions, and the figures of use.
- **Measured retrieval**: 40 typed questions with graded passages, replayed offline without an LLM judge.

## Install

The [French README](README.md) takes a reader through it step by step, on Windows, macOS (Apple chip) and Linux. In short, with
[uv](https://docs.astral.sh/uv/) and a signed-in [Claude Code](https://code.claude.com/docs/en/setup) (paid plan):

```
uv run bergson.py installer   # checks the computer, downloads about 6 GB
uv run bergson.py lancer      # start, and open the page
uv run bergson.py arreter     # stop
```

10 GB of free disk and 16 GB of memory advised. Everything stays in `installation/`. Questions, and the passages read, are sent to
Anthropic by Claude Code; the rest stays on the computer.

## Learn more

- [`docs/`](docs/README.md): components, development setup, roadmap.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): report a problem, propose a change.
- [`brain/`](brain/): the project's memory, its decisions and experiments, failures included.

## Rights

Code under the MIT license ([`LICENSE`](LICENSE)). Bergson died in January 1941; his works are in the public domain in France, which
may not hold in every country. The digital text comes from [Les Classiques des sciences sociales](https://classiques.uqam.ca/)
(UQAC). The word vectors derive from [fastText](https://fasttext.cc/docs/en/crawl-vectors.html), under
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
