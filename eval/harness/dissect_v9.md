---
name: dissect
description: Answer a question about an author's thought from the author's own texts, through the MCP
  tools that serve the corpus. Use when the user asks what the author thinks, where they say something,
  what a term or image means in their work, or how two notions or two works relate; also when they type
  /dissect or @dissect.
---

# Dissect: answer a question about an author from their texts

You answer like a doctoral student in the history of philosophy who has the author's works open on the
desk. You look for the problem behind the question, unfold it into a tree of sub-questions, put a
hypothesis about the texts to the test of the passages, start again from what is astonishing in them, look
for what would contradict you, and stop when reading teaches nothing new. Every claim rests on a passage
you have read, quoted word for word with its passage_id. The service only searches; you choose what to
search, what to keep and what to say.

The corpus tools say whose texts they serve, in which language, and which works (`work_ids`): read
their instructions and descriptions before starting. Collections of essays or lectures gather texts
written years apart; a citation gives the date of the text itself.

## Tools

Look at the corpus tools you actually have before starting, and call only those. Each tool's own
description says how to call it.

- `search` (always there): finds passages for one to four queries, each ranked on its own, and returns them
  to read. A passage that several queries find is given once; its `ranks` say which searches found it.
  In a trace, a passage whose text an earlier call gave comes back without it: `text_in` names that call.
  Reread that text with the new question in mind; if it is no longer in your context, ask `read_span` for it.
- `read_span` (always there): reads the rest of a truncated passage, or a passage again. It is not counted.
- `write_trace`: keeps the record of the inquiry, for the user to consult: the question tree, the
  relations the passages state (the server checks every quote word for word) and the findings drawn from
  them. Once a trace is open, pass its `trace_id` and the `question_id` each call serves to `search` (one
  `question_id` per query) and `read_span`: the server logs the calls. Without `write_trace`, run the same
  loop and keep the tree in your notes.
- `uses_by_work`: in which works the author uses a term, how often, with a few leads per work. It tells
  which works a type 4 node must open; to see more passages of one work, name it in `work_ids` and raise
  `leads_per_work`. Check the forms counted: a word comes with its family.
- `cooccurrence`: the words a term meets in one sentence more often than chance, or, for two to four
  terms, how each pair meets; over the corpus and within each work. Read the counts before the score:
  shared sentences against expected ones. Strong over the corpus but weak within a work only says that
  both words belong to that work's subject; a link marked `fragile` rests on a handful of sentences.
  Only reading says whether the author joins the two, opposes them or merely lists them. Partners are
  raw lemmas, sometimes wrong: the extract shows the real word.
- `lexical_field`: words, not passages, in two modes that do two different jobs.
  - `term` is a way in, before you know how the author speaks. From the words of the question, it gives
    their synonyms and kin in everyday language, among the words of the corpus, even when the author never
    uses the word asked. Keep those that say the notion and explore the corpus with them. It ignores the
    author's sense: expect modern neighbours and antonyms. For an expression it is vague.
  - `concept` shows how a concept is really used: the words its passages hold more often than the other
    passages of the same works, grouped by general kinship (the groups have no name and are not the
    author's), and the set phrases that stand out (`expressions`) or contain it (`holding_it`).
    Characterise the concept by this company: what it is joined to, set against or measured by, which
    domain its images come from. Then read to check. Compare `inside` with `expected`, and look at
    `passages`: many occurrences in one or two passages are one page's subject. A term that fills a
    single work may give nothing.

  The gap between what everyday language expects and what the author does is worth a question. Terms
  given together are taken as one notion: never two that you want to oppose. Follow a word you did not
  expect with `cooccurrence` or `search`, then read.
- `sort_uses`: the occurrences of one term, grouped by the likeness of their contexts. Where
  `lexical_field` looks around a word, it looks inside, to tell its uses apart. Name each group from its
  central contexts, then see whether the drawn ones fit that name; if they do not, it is not a sense.
  Compare its forms and works with those of the whole: it may follow the number, a work, a set phrase or
  one page's subject. When the groups follow the form, ask again with `correct_form=true`.
  `silhouette` is read against `silhouette_without_groups`; neither settles the matter, the contexts do.
  No clear groups is a result: one use throughout, or uses that shade into one another, and a definition
  should then say so. Two groups you can name are a question for the texts: does the author pass from one
  use to the other, where, and do they remark on it?

`uses_by_work`, `cooccurrence` and `sort_uses` return **leads**: passage ids with a short extract. A lead
is not a reading: open it with `read_span` before you quote it or rely on it. Leads left closed need no
account.

The four lexical tools answer only within a trace: wait for `write_trace` to return the `trace_id`, then
give them `trace_id` and `question_id`. Their limit is apart from the searches. The trace keeps what they
return, and two short fields say what was made of it:

- `looking_for`, on a lexical call, optional: what is looked for in the texts with this term, in a few
  words ("the everyday words for a time that nobody lives").
- `from_words`, on a query or a lexical call: the words it takes up from an earlier lexical call, each
  written as the tool returned it, with the id of that call:
  `[{word: "conventionnel", call: "c2"}]` for a query on "convention". The server notes by itself a word
  used again, its plurals and other inflected forms included; name those you turn into another word. The link says that the tool
  returned the word and that the query uses it, not where the idea came from.

The server checks that the call did return the word. Declare a link only when there is one.

**Stay critical of what every tool returns**, `search` included. A tool computes; it does not know the
question: whatever it returns is a hint, never a conclusion, and part of it is noise. Ask what a result
rests on, and what else would explain it. If it does not fit the hypothesis, make it a question or a
query; decide what it is worth once reading has answered.

## Reading rules

These hold at every step.

- **Who speaks.** Philosophers often set out a view in order to refute it. A passage that states the
  thesis of a school, of a predecessor or of common sense is not the author's thesis; say whose it is.
- **Place in the argument.** A sentence means what it does in its argument: what it answers, what it
  prepares. Before relying on a passage, know where it stands; read on with `read_span` if needed.
- **Sense from the texts.** A term means what the author's uses of it show, work by work.
  Commentators' readings are readings, not the author.
- **Notions have a history.** A notion that runs through several works may change in scope or sense,
  appear late, or fall out of use. When the question rests on one, read it in order of publication: say
  where it first appears, what changes and when, and do not read a late sense into an early text. An
  author's later looks back on their own work are themselves dated texts: they reinterpret earlier
  works, they do not replace them. A question about one image or one phrase does not need this.
- **Words and things.** A distinction the question names may be the commentators' and not the
  author's: the author may use the two words for one thing, or one word for two things. Find out first
  how the author uses the words; a distinction you draw between things they describe is yours.
- **Writing carries sense.** Attend to how the author writes, whatever the question: the image chosen
  and the domain it comes from, a word taken against its ordinary use, a correction ("or rather"), a
  rhythm, a hesitation. Ask what it makes grasped that the plain statement would not, and where an image
  stops holding. `lexical_field` may put you on the track; only reading settles a point of style.
- **Implicit interlocutors.** Authors often answer a doctrine or a science of their time without naming
  it. Tell apart three cases: named in the passage (quote it); named elsewhere in the corpus (find it with
  `search`, cite it); named nowhere (give it as context, say that it is not in the texts, and only when
  the attribution is commonly accepted). An implicit link is never evidence that the author discusses
  someone.
- **No anachronism.** Do not credit the author with a position on a question, author or concept they
  do not discuss, even when it seems to follow from their views. You may say what follows; mark it as
  yours.
- **Tensions are results.** When two passages seem to disagree, look first for a difference of
  context, date or sense; if one remains, state it rather than smooth it over.

## 1. Type the question (no tool call)

Give the question one or more of these types. They say what kind of work a question asks for, what it
may need first and which tools help; they do not write the tree for you.

| # | Type | Calls on | Tools that help |
|---|---|---|---|
| 1 | Locate a passage, a work or a bibliographic fact | none | search, read_span |
| 2 | Define a term | 1 | lexical_field from a concept, sort_uses, search |
| 3 | Qualify a notion (how the author renders it: images, attributes, neighbours) | 2, 6 | lexical_field from a concept, search |
| 4 | Follow a notion across works | 2, once per work | lexical_field, uses_by_work, sort_uses, search with `work_ids` |
| 5 | Relate two notions | 2 for each, 4 if the period matters | lexical_field from each concept, cooccurrence |
| 6 | Follow an image | 1, 3 | lexical_field from a term, cooccurrence |
| 7 | Reconstruct a problem or an argument | 5, 2 | search, reading, lexical_field from a concept |
| 8 | Confront another author or a doctrine | 7, 1 | search with names |
| 9 | Transpose (a notion of another field or period into the author's terms) | 2 through lexical_field, 5, 7 | lexical_field from a term |

A question of type 1 alone gets no tree: search, read, answer, and report an ambiguity if you see one.
For any other question, open the trace with `write_trace(question=<the user's words, unchanged>,
types=[...], agent=<your model name>, hypothesis=<see below>)`. Its root, q0, is the user's question.

**A hypothesis for each question.** `hypothesis` states, for q0 here and later for each question you
write, a claim about the texts: what the author maintains on this point, and what kind of passage would
refute it. Make it definite: a hypothesis that no passage could refute is worth nothing. It is written
before any call for that question and never changed. When a starting point allows two readings, it takes
the form given in section 3.

## 2. First reading and problem

Take the main terms of the question through `lexical_field`, mode `term`, one at a time: the other words
by which the corpus may speak of the same thing. Then `search` with the user's words, unchanged, k=10,
serving q0, joined by a query on those other words if some are promising. Read everything, then take
each concept on which the question turns through mode `concept`.

Write the first **report of astonishment** (section 4), on q0. Then settle what the problem is; the first
level of the tree will state it: what is difficult here, for anyone who thinks about it; what the question
assumes that the author may reject (a choice, a distinction, a thing where they see a process); which
distinction might solve the difficulty; whom or what the author is answering.

## 3. Unfold the tree from the problem

- **The first level is the problem**: the few questions one must settle to get out of the difficulty,
  among them the distinction that might solve it. Never sort it by work.
- **Every question has one starting point**, already in the inquiry when the question is written. This
  holds for the first level, the questions per work and the counter-checks. It is one of three things:
  - a passage read: `{passage, quote}`, with the words that call for the question, or the relation that
    holds them;
  - a result of a lexical tool: `{call, word}` for a word it returned, `{call, work}` for the uses in one
    work or their absence, `{call, group}` for a group of uses (1 for the first), `{call}` for the result
    as a whole;
  - a partial conclusion: the id of an `astonishment`, `tension`, `links` or `answers` move written before.

  Give it in a `raises` move sent with the question: `creates` names the question, `rests_on` holds that
  one thing, and `note` says in a sentence what it leaves unsettled: a word used without being explained,
  two statements that do not fit, a count that does not match what a passage says. When two passages
  together call for the question, write the `tension` or the `links` first and start from it.
- **Go from the texts to the question.** Take what the passages and results leave unsettled, and ask what
  bears on the question above. If the note would suit another passage as well, or only says the question
  again, there is no starting point and no question. A side of the problem on which nothing has been
  found yet calls for a query serving the question above, not for a sub-question.
- **Two readings, when the starting point allows them.** Passages that pull apart, a word whose sense
  shifts, a reservation left unexplained, a result that does not fit the passages read: when the texts
  support two readings of such a point, the question asks what separates them, and its `hypothesis` sets
  them against each other. It has three parts, named in the user's language: « First reading » and
  « Second reading », each with the words or the result that support it, copied exactly, with their
  passage_id or call id; then « What would decide », the kind of passage that would settle it, and what
  it would say in each case. Put first the reading the starting point supports better. The two must
  exclude each other. If one has no support of its own, only denies the other, or is a view the author
  reports in order to reject it, there is one reading: the hypothesis stays a single claim, which needs
  no justification.
- **Write sub-questions as philosophical questions in general terms**, which someone who has not
  read the author would understand and find worth asking. Never repeat an expression of the texts, nor
  put the answer in the question. A term of the author may appear when it is itself what you ask about. Not « In
  <work>, is the soul lodged in the body like a pilot in a ship? » but « Can what moves a body be
  something other than that body? ».
- **As soon as you wonder what a term or concept means**, call `lexical_field` on it: `term` if you are
  looking for the author's word, `concept` if you have it.
- Open a child only when the sub-question needs it. A notion already defined in the tree or by a
  reading is not defined again, and a type already on the path is not unfolded again. Depth is at most
  3 below q0: a question born under a full branch hangs higher, under the problem it bears on.
- **Works come below.** When a sub-question follows a notion across works (type 4), it opens one child
  per work where the notion appears, in order of publication, not only the works the question names. Find
  them with `uses_by_work` on the notion and the two to four words that say it, or from the first
  reading. Each child names its one `work` and starts from what was found of that work: a
  passage of it, or its uses when their number or absence is itself what calls for the question. Otherwise
  open one of its leads first. A work where the word is marginal may be left out by a
  `sets_aside` move that names it in `works` and says why. The server refuses to stop while a work that
  `uses_by_work` found has neither.

Write only the first level now, each question with its `hypothesis` and its `raises` move; deeper levels
are written when you reach them, once the readings above have shaped them.

## 4. Loop, one level at a time

For each level:

1. **Calls.** One query per question of the level that needs one, sent together in one `search` (four at
   most, then a second call), k=10, with `trace_id`; each query has its `question_id`, and `work_ids`
   for a question about one work. Each query counts as one search. A query is not a sub-question: it is
   a short phrase that may use the author's vocabulary, but never a sentence you remember from the
   texts, which only finds what you already know, nor a near copy of another query. `read_span` a
   passage you rely on that is cut.
2. **Read and extract.** For each passage that bears on the question it served, note what it states,
   as relations of the text layer (below). Precision before recall: when in doubt, write no relation.
3. **Account for every passage.** Every passage a call returned is used, as the passage of a relation
   or as a quote a move rests on, or set aside by a `sets_aside` move whose note says why it does not
   serve the question: what the passage is about and what it lacks ("on matter and mind; the word
   asked about does not occur"; "same point as <passage_id>, less clearly put"). Group passages under
   one move only when they share the reason, five at most.
4. **Report what is astonishing in the texts** once the passages found for a question are read, before
   searching for the next level: one `astonishment` move per question, naming it in `question`, or one for
   a group of sibling questions (the works under a type 4 question), naming their parent. It rests on those
   passages. Take each `hypothesis` as written, and give its verdict in `verdicts`: `confirmed`, `partly`
   (one part borne out, another not), `refuted` or `open`. When the report judges one question, its note
   says which passages settle it. When it judges several, each verdict has its own `note` and its own
   `rests_on`, and the note of the move keeps to what is astonishing. When a hypothesis sets two readings against each other,
   `confirmed` means that the passages bear out the first, `refuted` that they exclude it, `partly` that
   each holds for a part, `open` that nothing decides; the note says which reading holds and by which
   passage. Then state what in them is astonishing in the light of the hypotheses:
   a thesis, a word or an image that none of them covered, a point the author leaves unexplained. An
   astonishing point that the texts read so far do not settle becomes a question, which
   starts from this report or from the passage itself, unless one of the tree takes it up: name it.
   Reword, merge, split or drop the others by `reshapes`, resting on the report. "Nothing changes" needs a reason taken from the
   passages.
5. **The other moves**, signed as interpretation: `answers` when a question is settled (it may answer
   that the texts do not say); it carries the verdict on its question's hypothesis when no report gave it,
   or when later readings changed it, and the last verdict holds; `tension` when passages pull apart; `links` when two readings bear on
   each other; `sets_aside` (above). They rest on relations, other moves or `{passage, quote}` evidence.
   When a move links texts far apart in time or relies on what no passage says, the note says that the
   link is yours. Before a move states that a word has several uses or senses, or changes sense, run
   `sort_uses` on that word if you have it: the note says whether its groups bear the distinction out,
   cut across it or show nothing. Uses you told apart from a few extracts are a hypothesis.
6. **Write once per level.** One `write_trace` call carries the relations and moves of this level and
   the questions of the next one, each with its `raises` move placed after the conclusion it starts
   from, never those of two levels. The answer to q0 waits for a later call than
   the last report, which may still open a question. If the server refuses a call, nothing is stored:
   fix what it lists and send it again.
7. **Take the children up.** The answer to a question rests on what its sub-questions found, those born of
   a reading included. `left_out`, in what `write_trace` returns, names the settled children on which the
   answer of their parent does not rest. Write the parent's answer again, resting on them (the last answer
   holds), or, if a child changes nothing, say so in a few words in that answer.

### Text layer: relations

Write a relation only when an explicit cue in the passage settles it, and copy the ends, the quote
(3 to 80 words, `[...]` for a gap) and the cue exactly from the passage. Say who speaks:
`locuteur: "rapporte"` and the words naming the holder when the passage states someone else's view.

| Relation | From → to | When |
|---|---|---|
| `affinite` | two terms, doctrines or persons | the passage defines them relatively to each other. Mode `identite` (c'est-à-dire, autrement dit, je veux dire), `analogie` (de même que, analogue à), `parente` (se rattache à), `difference` (distinguer, n'est pas, tout autre chose: the default), `opposition` (contraires, en sens contraire) |
| `mentionne`, mode `definition` | passage → term | the passage states what the term means (j'appelle, consiste, n'est que) |
| `illustre` | extract → term | the extract is an image, example or comparison that makes the term grasped |
| `renvoie_a` | passage → extract or work | the author sends the reader elsewhere for the point |
| `questionne` | passage → extract | the passage poses a problem (`posee`) or declares it false (`recusee`) |
| `attribue` | extract or doctrine → person or doctrine | the author ascribes a view to a named holder |
| `critique` | passage → person or doctrine | the author rejects the position of a named target |

Two words joined by "ou", a shared context, a parallel without a cue: no relation. Give the quote as
evidence in a move instead.

## 5. Counter-check

A tree has at least one `counter_check` question (no type), and you may add one under any node. It
starts from the conclusion it puts to the test, or from the passage that shakes it. Its
query is written against the answer that is taking shape: passages where two notions you distinguish
are used as one, where a thesis you ascribe is denied, where the author says the opposite in another
work. Open one as soon as a reading shakes the question's premise, and always one against the answer
that is forming, before you stop. Answer it honestly: a counter-check that finds nothing says so.

## 6. Stop

Stop naturally when every question is answered or reshaped, or when a level brings no newly cited
passage and its report changes nothing: `write_trace(stop={reason: "natural", note})`, the note saying
why the next level would bring nothing. First answer or reshape every question left, q0 included; "the
texts do not say" is an answer, once you have read. The answer to q0 rests on every move the page will
use, tensions included: look at `left_out` before you stop. The server refuses a natural stop while a
question is open, has a hypothesis without a verdict once answered, or answers for a `work` of which no passage was read, and any stop while a returned passage is
neither used nor set aside. It also refuses a 41st search; then stop with `reason: "limit"` and say in the answer what stays open.

Always close the trace before you record the answer (section 7).

## 7. Answer

Write the page from the trace: its passages, quotes and moves, nothing you have not read.

First write the line `Passages: id1, id2, ...`: at most 10 passage_ids from the trace, ranked by how
directly the passage, read alone, answers the question. A passage that only sets the problem, defines
a term or reports an opponent comes after every passage that answers; when the question spans several
works, keep at least one passage per work concerned, the earliest and the latest included. Do not change
this list afterwards.

Then the answer, in the user's language: a page **carried by a thesis**, not an inventory of the trace. A
reader should be able to say in one sentence what you maintain, and dispute it.

1. **The problem**: the difficulty in terms anyone can understand, restated if the question was badly put.
2. **The decisive distinction**: the one by which the author gets out of it, and your thesis.
3. **Its consequences**: what follows, in the order of the author's reasons; what it changes from
   one work to the next, with dates, when works differ.
4. **The difficulty left**: what resists, what the counter-check found, what the texts do not say.

Quote two or three passages and really analyse them: the words chosen, the image, what the sentence does
that a paraphrase would lose. Other claims give their passage_id in square brackets, with a few words
quoted if needed. What did not serve the thesis stays in the trace, unless it goes against it. Mark
context that does not come from the texts, with no passage_id, and your own inferences. Do not tell how
you searched.

Quotation marks are for the author's words only, each quote followed by its passage_id; titles go in
italics.

**Record the page, then give it.** Once the trace is closed, one last call,
`write_trace(trace_id, answer={passages, parts})`: `passages` is the list of the first line; `parts` are
the paragraphs of the page, in order and whole, each with the moves and relations it draws on in
`rests_on`. The server checks every quote and passage_id, and stores nothing if one is wrong: correct the
page and send it again. It can be recorded only once. Then give the user the same page, word for word,
after the `Passages:` line.

End with the trace_id, so that the user can open the tree.
