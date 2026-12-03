#!/usr/bin/env python3
"""Pre-commit check: a staged change to a memory theme needs its component doc.

Each theme folder of the project memory (brain/wiki/<theme>/) has a status
file, docs/components/<theme>.md, derived from its notes. When a commit
stages a note of a theme without also staging that theme's doc, the doc may
have gone stale: the commit is refused. Update the doc, or skip the check
for a change with no effect on it (SKIP=component-docs git commit ...).

A theme folder without a doc is reported too.
"""

import subprocess
import sys
from pathlib import Path

NOTES = Path("brain/wiki")
DOCS = Path("docs/components")
# Not themes: entity declarations, sources and tasks never move into themes.
NOT_THEMES = {"registries", "sources", "tasks"}


def staged_files() -> list[Path]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMRD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [Path(line) for line in out.splitlines() if line]


def theme_of(path: Path) -> str | None:
    try:
        rel = path.relative_to(NOTES)
    except ValueError:
        return None
    if len(rel.parts) < 2 or rel.parts[0] in NOT_THEMES:
        return None
    return rel.parts[0]


def main() -> int:
    staged = staged_files()
    touched = {t for p in staged if (t := theme_of(p))}
    problems = []
    for theme in sorted(touched):
        doc = DOCS / f"{theme}.md"
        if not doc.exists():
            problems.append(f"theme '{theme}' has no {doc}: create it")
        elif doc not in staged:
            problems.append(f"notes of '{theme}' changed but {doc} is not staged")
    if not problems:
        return 0
    print("component docs may be stale:", file=sys.stderr)
    for p in problems:
        print(f"  - {p}", file=sys.stderr)
    print(
        "update the doc (what is in place, what remains), or skip with "
        "SKIP=component-docs if the change does not affect it",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
