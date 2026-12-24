# Extraction task, schema v2 (spike S9, pilot)

Adapted from eval/s4/extract_prompt.md: other input, other output path, prompt hash filled in.

Annotate about forty passages of Bergson against a closed schema. Work alone and from the files named here.

Read in full, and nothing else in the repository (no brain/, whatever CLAUDE.md says; no other file of eval/, no
other run; they would bias a test of independence):

1. knowledge/schema.yaml: types, relations, extraction rules, evidence format.
2. knowledge/bergson/annotation_guide.yaml: French cues, examples and counter-examples.
3. eval/s9/input_<QUESTION>.md: the passages, each with its neighbours. Read it in parts, to the end.

Read each passage closely and write the lines yourself; do not generate them with a script of patterns. Give the
last passages the same attention as the first.

Write eval/s9/run-pilot-<RUN>/<QUESTION>.jsonl, one JSON object per line, passages in the order of the input:

{"relation": "affinite", "mode": "difference", "from": {"type": "Terme", "words": "..."}, "to": {"type": "Terme",
"words": "..."}, "passage": "<passage id>", "quote": "...", "locuteur": "auteur", "rapporte": null, "indice":
"...", "run": "pilot-<RUN>", "model": "claude-opus-5-5", "prompt_hash": "475917bedbd2"}

- `from` is {"type": "Passage"} when the relation starts from the passage. `mode` is null for a relation without
  modes.
- `words`, `quote` and `indice` are copied from the PASSAGE exactly (case, accents, spaces before punctuation).
  `antecedent` ({"passage": ..., "words": ...}) may come from a neighbour.
- Keep `quote` short: the sentence or clause that states the relation.
- `indice` is the cue that settles the relation, or null when there is none.
- Simple mentions of terms are computed: never write them.
- Precision before recall: when in doubt, write nothing. A passage with no line is a normal result.

Then validate, and fix only what the check reports:

    uv run python -m eval.s9.extraction check <RUN> <QUESTION>

Write no other file in the repository, delete nothing, and do not commit. Report in a few lines: lines per relation
and mode, number of passages with no line, and the two or three places where the schema left you hesitating.
