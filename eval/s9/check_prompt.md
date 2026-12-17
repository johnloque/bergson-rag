# Check task (spike S9, pilot)

`eval/s9/blind/<PAGE>.md` is a page on a question about Bergson. Test every claim of every group against its passage.
Read only this file, the page, and the passages, with:

    uv run --group mcp python -m eval.s9.ask check-1 read_span <passage_id> [--start 800]

Open nothing else in the repository (no brain/, whatever CLAUDE.md says). For a doubtful passage you may also read
its neighbours in the same section (the number after `_p`, plus or minus 1).

For each claim, one verdict:

- `juste`: the passage does what the claim says, in the author's own name unless the claim says otherwise;
- `partiel`: the idea is there, but the claim overstates it, or its label (oppose, rapproche, ...) is the wrong one;
- `faux`: the passage does not say it, says the contrary, or states someone else's view given as the author's.

And for each group: does its title hold for all its passages (`oui`, `non`, with the ids that do not fit)?
Be strict and do not reward style. Say also whether every quote is verbatim.

Write `eval/s9/checks/<PAGE>.jsonl`, one object per claim:
{"page": "<PAGE>", "group": 1, "passage": "...", "label": "oppose", "verdict": "juste", "why": "...", "verbatim": true}
then one per group: {"page": "<PAGE>", "group": 1, "title_holds": true, "misfits": [], "why": "..."}

Write no other file, delete nothing, do not commit. Report in two lines: the counts per verdict, the groups that fail.
