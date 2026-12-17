"""knowledge/schema.yaml (generic ontology schema) and each corpus's annotation guide
(knowledge/<corpus>/annotation_guide.yaml): well-formed, consistent, and every example quotes
its passage verbatim."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / "knowledge"
SCHEMA = yaml.safe_load((KNOWLEDGE / "schema.yaml").read_text(encoding="utf-8"))
GUIDES = sorted(KNOWLEDGE.glob("*/annotation_guide.yaml"))
PARAGRAPHS_DIR = ROOT / "data" / "processed" / "paragraphs"
NOT_BUILT = not any(PARAGRAPHS_DIR.glob("*.json"))
LEVELS = {"core", "history_of_thought"}
SOURCES = {"text", "metadata", "computed"}
KINDS = ("types", "relations")


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_schema_entries_are_complete():
    common = {"level", "source", "definition", "not"}
    for kind, required in (("types", common), ("relations", common | {"domain", "range"})):
        for name, entry in SCHEMA[kind].items():
            assert required <= entry.keys(), f"{kind}.{name} lacks {required - entry.keys()}"
            assert entry["level"] in LEVELS, name
            assert entry["source"] in SOURCES, name


def test_relation_ends_are_declared_types():
    known = set(SCHEMA["types"]) | set(SCHEMA["ends"])
    for name, relation in SCHEMA["relations"].items():
        for end in relation["domain"] + relation["range"]:
            assert end in known, f"{name}: unknown type {end}"


def test_modes_are_defined():
    for name in ("affinite", "mentionne"):
        relation = SCHEMA["relations"][name]
        assert relation["modes"].keys() == set(relation["attributes"]["mode"]), name
    assert SCHEMA["relations"]["affinite"]["domain"] == SCHEMA["relations"]["affinite"]["range"]


def test_there_is_a_guide():
    assert GUIDES


@pytest.mark.parametrize("path", GUIDES, ids=lambda p: p.parent.name)
def test_guide_covers_the_schema(path):
    guide = _load(path)
    assert guide["corpus"] == path.parent.name
    assert guide["schema_version"] == SCHEMA["version"]
    for kind in KINDS:
        assert guide[kind].keys() == SCHEMA[kind].keys(), kind
        for name, entry in guide[kind].items():
            source = SCHEMA[kind][name]["source"]
            if source != "text":
                assert source in entry["example"], name
                continue
            assert "passage" in entry["example"], name
            assert entry["counter_example"].get("why"), f"{name}: counter-example without a reason"


@pytest.mark.skipif(NOT_BUILT, reason="data/processed/paragraphs not built")
@pytest.mark.parametrize("path", GUIDES, ids=lambda p: p.parent.name)
def test_guide_quotes_are_verbatim(path):
    texts = {
        p["paragraph_id"]: p["text"]
        for file in PARAGRAPHS_DIR.glob("*.json")
        for p in json.loads(file.read_text(encoding="utf-8"))
    }
    guide = _load(path)
    for kind in KINDS:
        for name, entry in guide[kind].items():
            more = entry.get("examples_more", [])
            cases = [entry["example"], entry.get("counter_example", {}), *more]
            for key, case in enumerate(cases):
                if "passage" in case:
                    passage = case["passage"]
                    assert passage in texts, f"{name}.{key}: unknown passage {passage}"
                    assert case["quote"] in texts[passage], f"{name}.{key}: quote not in {passage}"
