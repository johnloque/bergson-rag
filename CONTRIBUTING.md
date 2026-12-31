# Contributing

Bergson-RAG is maintained by one person. Reports from readers are as welcome as code, in French or in English.

## Report a problem

Open an [issue](https://github.com/johnloque/bergson-rag/issues) with what you did, what you saw, and your system. Issues are public:
read the files of `installation/journaux` before attaching them, and leave out any question you would rather keep to yourself.

- **A wrong answer**: give the question and the passage that contradicts it. A quote that is not in the text is a bug; a debatable
  interpretation is worth reporting too.
- **An error in the text of Bergson**: give the book, the page and the paragraph shown in the reference. The text itself is
  corrected in [bergson-synoptique](https://github.com/johnloque/bergson-synoptique).

## Propose a change

Open an issue first for anything beyond a small fix: [`docs/ROADMAP.md`](docs/ROADMAP.md) says what is planned, and `brain/` why some
options were already set aside. [`docs/README.md`](docs/README.md) explains the development setup, which shares nothing with a reader's
installation. By contributing you agree that your work is published under the MIT license of the project.

### Branches and commits

Never on `main`: one branch and one pull request per topic, kept small.

- Branch: `<type>/<short-kebab-case-description>`, for example `fix/empty-search`.
- Commit: [Conventional Commits](https://www.conventionalcommits.org/), `type(scope): description`.
- Types: `feat`, `fix`, `docs`, `refactor` (same behaviour), `chore` (tooling, CI, dependencies), and for branches `exp`: an
  experiment, with its metrics in the pull request before anything is adopted.
- The pull request says what changes and why. It is merged with its commits, so each should stand on its own.

### Checks

```
uv run --group eval --group mcp ruff check .
uv run --group eval --group mcp ruff format --check .
uv run --group eval --group mcp pytest -m "not slow"
cd frontend && npm run lint && npm test && npm run build
```

- CI runs the same. `uv run pre-commit install` runs part of them at each commit.
- Search changed: also run the slow tests, which load the models, one run at a time, and attach the metrics of the
  [offline replay](docs/components/evaluation.md). `tests/test_indexing.py` writes in the real index: leave it out
  (`--ignore=tests/test_indexing.py`) unless the index can be rebuilt.
- Installation changed (`bergson.py`, `scripts/prepare_installation.py`): the `Installation` workflow tries it on Windows and Linux.
- Page, texts or a model changed: readers only get it from a new archive, see
  [Installation by a reader](docs/components/architecture.md#installation-by-a-reader).
- No new dependency without discussing it, no secret, and no conversation or trace of a real person.

### Memory and docs

`brain/` holds the decisions, experiments and limitations of the project; its rules are in [`brain/AGENTS.md`](brain/AGENTS.md). A change
that settles or overturns something updates it in the same commit, with the matching page of `docs/components/`.

## Publish an archive for the readers

1. `uv run --group mcp python -m scripts.make_archive --number N`, then paste the lines it prints in `pyproject.toml`.
2. Try it from a fresh copy: `BERGSON_ARCHIVE=<file> uv run bergson.py installer`, then `scripts/try_installation.py`.
3. Publish the file as a GitHub release `textes-N`, **then** merge the branch: `main` is what readers download, and it names the
   archive.
