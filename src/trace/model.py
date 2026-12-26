"""What an agent sends to write its trace. Field names in English, content in the
corpus language. The stored trace is these items as JSON, plus what the server adds."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class WordRef(BaseModel):
    word: str = Field(min_length=1, description="The word, as the tool returned it")
    call: str = Field(description="The lexical call that returned it, e.g. c2")


class ResultRef(BaseModel):
    """A result of a lexical tool, which returns no passage: at most one of word, work, group;
    none for the result as a whole."""

    model_config = ConfigDict(extra="forbid")

    call: str = Field(description="The lexical call that returned it, e.g. c2")
    word: str | None = Field(default=None, min_length=1, description="A word, as returned")
    work: str | None = Field(
        default=None, description="work_id: the uses in that work, or their absence"
    )
    group: int | None = Field(default=None, ge=1, description="A group, 1 for the first")


class Question(BaseModel):
    """A question of the tree. A `raises` move of the same call says what it starts from."""

    id: str = Field(description="q1, q2, ...; q0 is the user's question, created with the trace")
    parent: str = Field(description="Id of the parent question; every node leads back to q0")
    text: str = Field(min_length=1)
    kind: Literal["question", "counter_check"] = "question"
    type: int | None = Field(
        default=None, ge=1, le=9, description="Query type 1-9; required unless a counter_check"
    )
    work: str | None = Field(
        default=None,
        description="work_id of the one work this question is about; under a type 4 question, one "
        "question per work",
    )
    hypothesis: str | None = Field(
        default=None,
        min_length=1,
        description="Before any call for this question: a claim on what the texts say, and what "
        "would refute it",
    )


class Antecedent(BaseModel):
    passage: str
    words: str = Field(min_length=1, description="Words of that passage the end stands for")


class End(BaseModel):
    type: Literal["Passage", "Terme", "Personne", "Doctrine", "Oeuvre", "Extrait"]
    words: str | None = Field(
        default=None, description="Words of the passage, copied exactly; none for a Passage"
    )
    antecedent: Antecedent | None = None


class Relation(BaseModel):
    """Text layer: what the passage states, under knowledge/schema.yaml."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(description="r1, r2, ...")
    relation: Literal[
        "affinite", "mentionne", "renvoie_a", "illustre", "questionne", "attribue", "critique"
    ]
    mode: str | None = Field(
        default=None,
        description="affinite: identite|analogie|parente|difference|opposition; mentionne: "
        "definition; questionne: posee|recusee",
    )
    source: End | None = Field(
        default=None, alias="from", description="Omit when the passage itself is the start"
    )
    target: End = Field(alias="to")
    passage: str = Field(description="A passage returned by a call of this trace")
    quote: str = Field(description="Verbatim, 3 to 80 words; [...] marks a gap")
    cue: str = Field(min_length=1, description="The explicit cue, verbatim inside the quote")
    locuteur: Literal["auteur", "rapporte"]
    rapporte: str | None = Field(default=None, description="Words naming the holder, if any")
    question: str = Field(description="The question this reading served")
    call: str | None = Field(default=None, description="The call that returned the passage")


class Evidence(BaseModel):
    passage: str
    quote: str


class Verdict(BaseModel):
    """What the passages make of the hypothesis of one question."""

    question: str
    verdict: Literal["confirmed", "partly", "refuted", "open"] = Field(
        description="partly: the passages bear out one part of it and not another"
    )
    note: str | None = Field(
        default=None,
        min_length=1,
        description="What the passages say of it; required when the move judges several questions",
    )
    rests_on: list[str | Evidence] = Field(
        default_factory=list,
        description="Relation or move ids, or {passage, quote}; required, unless open, when the "
        "move judges several questions",
    )


class Move(BaseModel):
    """Interpretation layer: findings drawn from the passages."""

    id: str = Field(description="m1, m2, ...")
    kind: Literal[
        "astonishment", "raises", "tension", "links", "answers", "reshapes", "sets_aside"
    ] = Field(
        description="astonishment: what the passages just read make of the hypotheses, and what in "
        "them is astonishing in that light; it "
        "rests on at least one relation or quote. raises: gives a new question its starting point"
    )
    note: str = Field(
        min_length=1,
        description="The finding, in plain words; raises: what the starting point leaves unsettled",
    )
    rests_on: list[str | Evidence | ResultRef] = Field(
        default_factory=list,
        description="Relation or move ids, or {passage, quote}. raises: exactly one starting "
        "point, a passage ({passage, quote} or a relation id), a result of a lexical "
        "tool ({call} with word, work or group) or an earlier astonishment, tension, links or "
        "answers move",
    )
    question: str | None = Field(
        default=None, description="Required for tension and answers: the question concerned"
    )
    creates: str | None = Field(default=None, description="raises: the new question")
    action: Literal["merge", "redirect", "split", "drop"] | None = Field(
        default=None,
        description="reshapes: merge [a, b] puts a into b; redirect [old, new]; "
        "split [old, new1, new2...]; drop [q...]",
    )
    questions: list[str] = Field(default_factory=list, description="reshapes: questions concerned")
    passages: list[str] = Field(
        default_factory=list,
        description="sets_aside: returned passages left unused, at most 5 that share one precise "
        "reason; the note says it",
    )
    works: list[str] = Field(
        default_factory=list,
        description="sets_aside: work_ids where the term occurs but that get no question of their "
        "own; the note says why",
    )
    verdicts: list[Verdict] = Field(
        default_factory=list,
        description="astonishment: one per question whose hypothesis the passages judge; answers: "
        "that of its own question. The last one written on a question holds",
    )


class Stop(BaseModel):
    reason: Literal["natural", "limit"]
    note: str = Field(min_length=1)


class AnswerPart(BaseModel):
    text: str = Field(
        min_length=1,
        description="A paragraph of the page, in Markdown, exactly as the user will read it",
    )
    rests_on: list[str] = Field(
        default_factory=list, description="Moves and relations this paragraph draws on"
    )


class Answer(BaseModel):
    """The page given to the user, recorded once the trace is closed."""

    passages: list[str] = Field(
        max_length=10, description="The passages that answer best, best first: the `Passages:` line"
    )
    parts: list[AnswerPart] = Field(min_length=1, description="The whole page, in order")
