#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml"]
# ///
"""Claude Code Stop hook: ask the agent to rewrite HOT.md once enough memory files changed since it was written.

The Stop event fires at the end of every agent turn, not at the end of the session. To avoid a HOT.md rewrite
after each turn, the hook blocks only when at least `limits.hot_refresh_changes` files (SCHEMA.md, default 5)
changed since HOT.md was last written; smaller leftovers are caught up at the next session start by
claude_session_start.py. Skips when the payload says a stop hook is already active.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from brain_lib import changed_since_hot, load_schema  # noqa: E402

ROOT = HERE.parent
DEFAULT_THRESHOLD = 5


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        data = {}
    if data.get("stop_hook_active"):
        return 0
    try:
        threshold = int(
            load_schema(ROOT).get("limits", {}).get("hot_refresh_changes", DEFAULT_THRESHOLD)
        )
    except Exception:  # noqa: BLE001
        threshold = DEFAULT_THRESHOLD
    changed = changed_since_hot(ROOT)
    if len(changed) >= threshold:
        names = ", ".join(p.relative_to(ROOT).as_posix() for p in changed[-5:])
        print(
            json.dumps(
                {
                    "decision": "block",
                    "reason": f"{len(changed)} memory files changed since {ROOT.name}/HOT.md was last written (latest: {names}). Rewrite {ROOT.name}/HOT.md now: recent context, open threads and next step, 60 lines at most.",
                }
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
