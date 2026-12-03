#!/bin/sh
# Git pre-commit hook: run the full memory check before every commit.
# Installed by init_brain.py --install-git-hook (the placeholder below is replaced by the brain folder name).
ROOT="$(git rev-parse --show-toplevel)"
BRAIN="$ROOT/__BRAIN__"
[ -d "$BRAIN" ] || exit 0
# The scripts need PyYAML: run them through uv (inline PEP 723 dependency), else through a python3 that has it.
# When neither is available, skip with a warning rather than block every commit of the repository.
if command -v uv >/dev/null 2>&1; then
  RUN="uv run --quiet --script"
elif python3 -c "import yaml" >/dev/null 2>&1; then
  RUN="python3"
else
  echo "brain check skipped: install uv, or PyYAML for python3, to enable it" >&2
  exit 0
fi
if ! $RUN "$BRAIN/.hooks/check.py" --brain "$BRAIN" --level full; then
  echo "brain check failed: commit aborted (fix the errors above, then run .hooks/generate.py if files are stale)" >&2
  exit 1
fi
