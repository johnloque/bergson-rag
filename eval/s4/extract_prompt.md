# Extraction task, schema v2 (spike S4)

Annotate ten passages of Bergson against a closed schema. Work alone and from the files named here.

Read in full, and nothing else in the repository (no brain/, no other file of eval/, no other run; they would
bias a test of independence):

1. knowledge/schema.yaml: types, relations, extraction rules, evidence format.
2. knowledge/bergson/annotation_guide.yaml: French cues, examples and counter-examples.
3. eval/s4/input_21-30.md: the passages, each with its two neighbours.

Read each passage closely and write the lines yourself; do not generate them with a script of patterns.

Write eval/s4/run-<RUN>/evidence.jsonl, one JSON object per line, passages in the order of the input:

{"relation": "affinite", "mode": "difference", "from": {"type": "Terme", "words": "..."}, "to": {"type": "Terme",
"words": "..."}, "passage": "<passage id>", "quote": "...", "locuteur": "auteur", "rapporte": null, "indice":
"...", "run": "<RUN>", "model": "claude-opus-5-5", "prompt_hash": "<HASH>"}

- `from` is {"type": "Passage"} when the relation starts from the passage. `mode` is null for a relation without
  modes.
- `words`, `quote` and `indice` are copied from the PASSAGE exactly (case, accents, spaces before punctuation).
  `antecedent` ({"passage": ..., "words": ...}) may come from a neighbour.
- `indice` is the cue that settles the relation, or null when there is none.
- Simple mentions of terms are computed: never write them.
- Precision before recall: when in doubt, write nothing. A passage with no line is a normal result.

Then validate, and fix only what the check reports:

    uv run python eval/s4/review.py <RUN> --passages 21-30 --check-only

Write no other file and do not commit. Report in a few lines: lines per relation and mode, passages with no line,
and the two or three places where the schema left you hesitating, with what you hesitated between.
