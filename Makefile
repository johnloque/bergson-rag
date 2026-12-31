# For whoever works on the project (docs/README.md); a reader installs with bergson.py.

.PHONY: fetch-data build-index build-vectors mcp mcp-stop

# Fetches the paragraph-level XML corpus (scripts/fetch_corpus.sh). First
# step, no other dependency.
fetch-data:
	./scripts/fetch_corpus.sh

# Sprint 1 ingestion + Sprint 2 indexing, run on the HOST via uv (not
# inside a container: these scripts need the dev venv's spaCy model, and
# talk to Qdrant over its published host port, not the internal Docker
# network). Starts qdrant if it isn't already running.
build-index:
	docker compose up -d qdrant
	uv run python scripts/run_ingestion.py
	uv run python scripts/build_index.py
	uv run python scripts/build_lexicon.py

# fastText vectors for the lexical_field tool: downloads the pretrained French file
# once (1.3 GB), keeps what the corpus needs (104 MB, 20 s). After build-index.
FASTTEXT := models_cache/fasttext/cc.fr.300.vec.gz
build-vectors:
	mkdir -p $(dir $(FASTTEXT))
	test -f $(FASTTEXT) || { curl -fL -o $(FASTTEXT).part \
		https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.fr.300.vec.gz \
		&& mv $(FASTTEXT).part $(FASTTEXT); }
	uv run python scripts/build_vectors.py

# One MCP server in the background for every Claude Code session (.mcp.json points to it):
# 6.3 GB once instead of per session. Run it again after a code change or build-index.
mcp:
	docker compose up -d --wait qdrant
	uv run --group mcp python -m scripts.serve_mcp start

mcp-stop:
	uv run --group mcp python -m scripts.serve_mcp stop
