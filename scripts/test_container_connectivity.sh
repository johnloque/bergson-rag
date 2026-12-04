#!/usr/bin/env bash
set -euo pipefail

# Container-to-container connectivity check (docs/legacy/dockerization.md):
# confirms the api container reaches qdrant by its internal Docker service
# name and the native ml_service via host.docker.internal -- the
# counterpart to test_frontend_arg.sh, which checks the opposite direction
# (the browser must NEVER use internal service names).
#
# Usage: ./scripts/test_container_connectivity.sh
# Requires: `docker compose up` / `make run` already complete, and
# `make setup-ml-service` for the ml_service check.

echo "api -> qdrant (http://qdrant:6333/healthz):"
docker compose exec -T api curl -fsS http://qdrant:6333/healthz
echo " OK"

echo "api -> host ml_service (http://host.docker.internal:8100/docs):"
docker compose exec -T api curl -fsS -o /dev/null http://host.docker.internal:8100/docs
echo " OK"
echo ""
echo "OK: api reaches qdrant by internal service name and the native"
echo "ml_service via host.docker.internal."
