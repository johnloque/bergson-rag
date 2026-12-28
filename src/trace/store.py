"""Where traces live. Beta: one JSON file per trace; SQLite later, behind the same
methods, so the service and its fronts do not change."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Protocol

TRACE_ID = re.compile(r"t-\d{8}-[0-9a-f]{8}")


class TraceStore(Protocol):
    def exists(self, trace_id: str) -> bool: ...
    def load(self, trace_id: str) -> dict: ...
    def save(self, trace: dict) -> None: ...


class JsonTraceStore:
    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)

    def _path(self, trace_id: str) -> Path:
        if not TRACE_ID.fullmatch(trace_id):  # also keeps paths inside the directory
            raise KeyError(trace_id)
        return self.directory / f"{trace_id}.json"

    def exists(self, trace_id: str) -> bool:
        try:
            return self._path(trace_id).exists()
        except KeyError:
            return False

    def load(self, trace_id: str) -> dict:
        path = self._path(trace_id)
        if not path.exists():
            raise KeyError(trace_id)
        return json.loads(path.read_text(encoding="utf-8"))

    def ids(self) -> list[str]:
        """Every trace kept, oldest day first."""
        return sorted(p.stem for p in self.directory.glob("t-*.json") if TRACE_ID.fullmatch(p.stem))

    def save(self, trace: dict) -> None:
        path = self._path(trace["trace_id"])
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(trace, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(temporary, path)
