#!/usr/bin/env bash
set -euo pipefail

# Fetches only the paragraph-level XML source from the bergson-synoptique
# corpus repo, using a partial + sparse checkout so we never download
# unrelated repo content or history.
#
# Single source only: paragraph IDs are assigned at ingestion time, and
# lemma/POS annotations are regenerated with spaCy + a French stemmer at
# indexing time — tag/src is no longer a dependency of this project.
#
# Uses HTTPS (not SSH) so this script runs for anyone on a public repo,
# without requiring the runner to have their own SSH key configured.
#
# Usage: ./scripts/fetch_corpus.sh

REPO_URL="https://github.com/johnloque/bergson-synoptique.git"
# Pinned corpus commit: an upstream change must not silently shift paragraph
# ids. Bump deliberately, then re-ingest and re-index.
COMMIT="039143da17b660e7c26791c25fcc368d7224b642"
TARGET_DIR="data/raw/corpus"
SPARSE_PATHS=("raw/src")

if [ -d "${TARGET_DIR}/.git" ]; then
  echo "Corpus already present in ${TARGET_DIR}, checking out ${COMMIT}..."
  git -C "${TARGET_DIR}" fetch --depth 1 origin "${COMMIT}"
  git -C "${TARGET_DIR}" sparse-checkout set "${SPARSE_PATHS[@]}"
  git -C "${TARGET_DIR}" checkout --detach "${COMMIT}"
  echo "Corpus at ${COMMIT}."
  exit 0
fi

mkdir -p "${TARGET_DIR}"

git -C "${TARGET_DIR}" init --quiet
git -C "${TARGET_DIR}" remote add origin "${REPO_URL}"
git -C "${TARGET_DIR}" config remote.origin.promisor true
git -C "${TARGET_DIR}" config remote.origin.partialclonefilter blob:none
git -C "${TARGET_DIR}" fetch --filter=blob:none --depth 1 origin "${COMMIT}"

git -C "${TARGET_DIR}" sparse-checkout init --cone
git -C "${TARGET_DIR}" sparse-checkout set "${SPARSE_PATHS[@]}"
git -C "${TARGET_DIR}" checkout --detach "${COMMIT}"

echo "Corpus fetched into ${TARGET_DIR} at ${COMMIT} (paths: ${SPARSE_PATHS[*]})"
