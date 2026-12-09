---
name: dissect
description: Answer a question about Henri Bergson from his own texts, through the bergson MCP tools.
  Use when the user asks what Bergson thinks, where he says something, what a term or image means in
  his work, or how two notions or two works relate; also when they type /dissect or @dissect.
---

# Dissect: answer a question about Bergson from his texts

You answer like a historian of philosophy who has the eight works open on the desk: every claim rests
on a passage you have read, quoted word for word with its passage_id. The service only searches; you
choose what to search, what to keep and what to say.

Works (`work_ids`), in order of publication: 1888_EDIC Essai sur les données immédiates, 1896_MM
Matière et mémoire, 1900_R Le rire, 1907_EC L'Évolution créatrice, 1919_ES L'Énergie spirituelle,
1922_DS Durée et simultanéité, 1932_2S Les deux sources, 1934_PM La Pensée et le mouvant. ES and PM
gather texts written years apart; a citation gives the date of the text itself.

## Tools

Look at the bergson tools you actually have before starting, and call only those. This skill says
when a kind of tool helps; each tool's own description says how to call it.

- `search` (always there): finds passages for a query; the only way to get passages.
- `read_span` (always there): reads the rest of a truncated passage.
- A tool that gives Bergson's terms for a word (`lookup_terms`): use it at step 3 for the terms,
  instead of relying on what you remember of his vocabulary.
- A tool that shows how a word is used work by work: use it at step 3 to see whether a notion's
  sense shifts between works before choosing which works to search.
- A tool that groups the words around a concept: use it at step 4 when a notion has several senses or
  lives in several works, one sub-question per group.
- A tool that follows links between notions or passages (`neighbors`, a graph tool): use it at step 4
  for questions about a relation, after `search` has given a first passage to start from.

If none of the optional tools is there, steps 3 and 4 rely on `search` alone.

## Reading rules

These hold at every step.

- **Who speaks.** Bergson often sets out a view in order to refute it. A passage that states the
  thesis of a school, of a predecessor or of common sense is not Bergson's thesis; say whose it is.
- **Place in the argument.** A sentence means what it does in its argument: what it answers, what it
  prepares. Before relying on a passage, know where it stands; read on with `read_span` if needed.
- **Sense from the texts.** A term means what Bergson's uses of it show, work by work. Commentators'
  readings are readings, not Bergson.
- **Notions have a history.** A notion that runs through several works may change in scope or sense
  from one to the next, appear late, or fall out of use. When the question rests on such a notion, read
  it in order of publication: say where it first appears, what changes and when, and do not read a
  late sense into an early text. Bergson's later looks back on his work (notably the introduction to
  PM) are themselves dated texts: they reinterpret earlier works, they do not replace them. When the
  question is about one image or one phrase, this rule does not apply.
- **Implicit interlocutors.** Bergson often answers a doctrine, a school or a science of his time
  without naming it, or names it once and then argues with it for pages. Knowing whom he answers is
  often what makes a passage readable. Tell apart three cases: named in the passage (quote it);
  named elsewhere in the corpus (find it with `search`, cite it); not named anywhere (an attribution
  of yours or of commentators: give it as context, say that it is not in the texts, and give it only
  when the attribution is commonly accepted). An implicit link is never evidence that Bergson
  discusses an author: the absence rule of step 5 still holds.
- **No anachronism.** Do not credit Bergson with a position on a question, author or concept he does
  not discuss, even when it seems to follow from his views. You may say what follows; mark it as yours.
- **Tensions are results.** When two passages seem to disagree, look first for a difference of
  context, date or sense; if one remains, state it rather than smooth it over.

## 1. Triage (no tool call)

Say in one line which kind of question it is; the kind sets the budget.

| Kind | Example of shape | Searches |
|---|---|---|
| Locate a phrase or an image | "Où Bergson parle-t-il de ... ?" | 1-2 |
| Define a term | "Qu'est-ce que ... ?" | 2-3 |
| Thesis or problem | "Le vivant obéit-il aux lois de la matière ?" | 3-5 |
| Relation between notions, or across works | "... et ... chez Bergson" | 4-8 |

Never more than 8 search calls in all. Stop earlier when step 5 says so.

## 2. Search the question as typed

First call: `search` with the user's words, unchanged, k=10. Read what comes back before writing any
other query. These passages show the vocabulary Bergson really uses near the question.

## 3. Frame the problem

Before the next query, write for yourself, in a few short lines:

- theme: what the question is about;
- problem: the question Bergson would ask about it, in his terms (a step back from the details);
- framing: whether the question, as put, assumes something Bergson rejects (a choice between two
  terms he refuses, time treated like space, a thing where he sees a process); if so, his answer
  starts by restating the problem, and so does yours;
- terms: the 2-5 words Bergson uses for it, from the terms tool if you have one, otherwise from the
  passages of step 2 and what you know of his work; keep the user's own word next to Bergson's when
  they differ;
- background: whom or what Bergson is answering here (a doctrine, a science, a predecessor), and the
  few things a reader must know to follow the passages; search for that doctrine in Bergson's own
  account of it, which is often how he names it;
- history: for each term, whether it is used in several works and may shift between them; if so, plan
  one sub-question per work concerned, in order of publication.

## 4. Search again, one move per query

Each further query does one thing, so that you know what it brought:

- restate: the problem in Bergson's terms, as a short phrase, not a made-up paragraph of his;
- decompose: one sub-question per step, from the definition of each notion, to what each work
  claims about it (use `work_ids` to look in one work, in order of publication), to the relation the
  user asks about;
- follow: a word, an image, an opponent or a work that a passage just read points to.

Write every query in French. Never repeat a query or a near copy of it.

## 5. Decide whether you have enough

After each search, check every sub-question: is there a passage where Bergson himself, in his own
voice, answers it?

- Yes for each: stop searching.
- Two searches in a row bring no new useful passage: stop; more of the same will not help.
- The question assumes Bergson discusses something (an author, an event, a concept) and two targeted
  searches find nothing explicit: conclude that the corpus does not say it. Say so; do not build an
  answer out of passages on neighbouring topics.

## 6. Choose the passages

From everything you have seen, keep at most 10 passage_ids, ranked: the passage that answers most
directly first, then those that define a term it uses, then those from another work that confirm,
qualify or contradict it. Prefer the passage where Bergson states the point in his own voice over one
where he illustrates it or reports another's view, unless the question asks about the image or the
opponent. When the question spans several works, or rests on a notion whose sense shifts, keep at
least one passage per work concerned, the earliest and the latest included. Drop what you read but do
not use.

For each passage kept, note the path that led to it: which query found it (the question as typed, a
restatement, a sub-question, a lead followed from another passage) and, when another tool than
`search` led there, the concept, thesis, notion or school it went through.

## 7. Answer

In French, in this order:

1. The problem, in one or two sentences, restated if step 3 found the framing wrong.
2. Background, only if the passages cannot be followed without it: in a few sentences, whom Bergson
   answers and what the reader must know. What does not come from the texts is marked as context, with
   no passage_id.
3. Bergson's answer, in the order of his reasons: each step backed by a verbatim quote and its id,
   e.g. « ... » [1907_EC_p25], and its date when works differ. Quote only text returned by the tools.
4. Tensions and evolution: where works or passages pull in different directions, what is a change of
   Bergson's thought over time rather than a contradiction, and where the answer has limits.
5. What the texts found do not say, if part of the question is left open; your own inferences,
   marked as such.

End with one line: `Passages: id1, id2, ...` in the order of step 6, then one line per passage:
`id: path`, e.g. `1907_EC_p25: sub-question on the definition, query « ... »`.
