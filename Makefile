.PHONY: fetch-data build-index build-vectors setup-ml-service mcp mcp-stop run quickstart test-connectivity test-frontend-arg smoke-test

# Fetches the paragraph-level XML corpus (scripts/fetch_corpus.sh). First
# step, no other dependency.
fetch-data:
	./scripts/fetch_corpus.sh

# Sprint 1 ingestion + Sprint 2 indexing, run on the HOST via uv (not
# inside a container: these scripts need the dev venv's spaCy model, and
# talk to Qdrant over its published host port, not the internal Docker
# network). Starts qdrant if it isn't already running; does not touch
# api/frontend.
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

# Native ml_service setup (docs/legacy/dockerization.md, feat/native-ml-service) --
# the fast, default path for dense/sparse embedding and cross-encoder
# reranking: installs no new software (deps already declared in
# pyproject.toml), just starts `uvicorn` directly on the host (Metal-
# accelerated on Apple Silicon) and verifies all three endpoints with real
# requests. NOT Docker-based -- no service block for this exists in
# docker-compose.yml. See scripts/setup_ml_service.sh.
setup-ml-service:
	./scripts/setup_ml_service.sh

# One MCP server in the background for every Claude Code session (.mcp.json points to it):
# 6.3 GB once instead of per session. Run it again after a code change or build-index.
mcp:
	docker compose up -d --wait qdrant
	uv run --group mcp python -m scripts.serve_mcp start

mcp-stop:
	uv run --group mcp python -m scripts.serve_mcp stop

# Brings up qdrant, api, and frontend, building any image that's missing
# or stale. api talks to native ml_service via ML_SERVICE_URL, which
# defaults to http://host.docker.internal:8100 (see `make
# setup-ml-service`, above). api
# won't actually start serving until qdrant reports healthy, and frontend
# won't start until api is healthy in turn -- no manual wait needed here.
run:
	docker compose up -d --build

# Dependency order actually implemented: fetch-data -> build-index ->
# setup-ml-service -> run.
#   - build-index must follow fetch-data: it ingests data/raw/corpus,
#     which doesn't exist until fetch-data runs.
#   - build-index must precede a *useful* run: an api container against an
#     empty Qdrant collection starts and reports healthy fine, it just has
#     nothing to retrieve.
#   - setup-ml-service only needs to finish before a real search
#     -- api's own healthcheck (GET /docs, no model call involved)
#     starts and reports healthy either way -- but it is ordered before
#     `run` here so `make quickstart` leaves a
#     fully working stack with no follow-up step required.
quickstart: fetch-data build-index setup-ml-service run
	@echo ""
	@echo "Stack is up: frontend http://localhost:3000, api http://localhost:8000"
	@echo "Run 'make smoke-test' to verify the search end to end."

# Sprint 9 test targets (docs/legacy/ROADMAP.md), run against an already-running
# stack (`make run` or `make quickstart`).
test-connectivity:
	./scripts/test_container_connectivity.sh

test-frontend-arg:
	./scripts/test_frontend_arg.sh

smoke-test:
	uv run --group mcp python -m scripts.smoke_test
