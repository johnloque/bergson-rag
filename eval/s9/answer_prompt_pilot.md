# Answer task (spike S9, pilot)

Your run is <RUN> (question, then condition number). Answer one question on Bergson by splitting it and by
grouping passages. Work alone.

You may read only: this file, `.claude/skills/dissect/SKILL.md`, and your question in `eval/s9/questions.yaml`. Open
nothing else in the repository: no brain/ (CLAUDE.md's session-start instruction does not apply to you), no other
file of eval/ or data/, no script. The corpus is reached only through these commands:

    uv run --group mcp python -m eval.s9.ask <RUN> search "<query>" [--works 1907_EC ...]     5 calls at most
    uv run --group mcp python -m eval.s9.ask <RUN> read_span <passage_id> [--start 800]
    uv run --group mcp python -m eval.s9.ask <RUN> links "<word>" ["<second word>"]           10 calls at most

`links` exists only if your condition is 2 or 3. It gives what a set of passages says of a word, or of two words
together: counts of mentions by work, then links by mode and work, each with a quote and its passage. Its answers are
leads, sometimes wrong and never complete: read the passage before relying on one, and conclude nothing from an
absent link. Use it where the skill speaks of a tool that follows links between notions: after step 2, to frame the
problem and to see which notions are opposed or likened, in which works.

Work ids: 1888_EDIC, 1896_MM, 1900_R, 1907_EC, 1919_ES, 1922_DS, 1932_2S, 1934_PM.

Follow the dissect skill for steps 1 to 5 (reading rules included), with two changes: keep up to 14 passages, and
replace step 6 by the page below. Write it to `eval/s9/answers/<RUN>.md`, in French, 600 words at most:

    # <the question>

    ## Découpage
    The sub-questions the question splits into (2 to 5), one line each, in the order of the argument.

    ## Groupes
    ### 1. <title of the group: the point these passages share>
    - **<oppose | rapproche | identifie | définit | rapporte | critique | affirme>** : <what the passage does, in one
      sentence> « <short verbatim quote> » [passage_id]
    (2 to 5 groups, 1 to 4 passages each; a group may cross works)

    ## Réponse
    3 to 5 sentences. Tensions and changes between works included. Mark your own inferences as such.

Each claim must be checkable from its passage alone. Quotes are copied exactly, 30 words at most.
The page must not say how a passage was found: no mention of tools, links, searches, counts, cues or condition.
Write the paths (passage id, then the command that led to it) to `eval/s9/answers/<RUN>.paths.md` instead.

Write no other file, delete nothing, do not commit. Report in three lines at most: calls used, and whether `links`
changed your splitting or your groups, if you had it.
