#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Claude Code SessionStart hook: flag a HOT.md that is older than the memory changes it should summarise.

Complements claude_stop_hot.py, which leaves small changes for later: whatever the last session did not fold
into HOT.md is reported here, and the agent catches up from the journal. Prints nothing when HOT.md is current
(SessionStart stdout is added to the agent's context).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from brain_lib import changed_since_hot  # noqa: E402

ROOT = HERE.parent


def main() -> int:
    changed = changed_since_hot(ROOT)
    if changed:
        names = ", ".join(p.relative_to(ROOT).as_posix() for p in changed[-10:])
        print(
            f"{ROOT.name}/HOT.md is older than {len(changed)} memory change(s) (latest: {names}). "
            f"Before other work, read the journal entries since its 'updated' date and rewrite {ROOT.name}/HOT.md."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
