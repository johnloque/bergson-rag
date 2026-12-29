// Reads an inquiry: which call brought a passage, what the agent drew from it, how a term led from
// one call to the next. Pure functions; a link is given only when the trace or the server's
// computation holds it, and says which.

import type {
  Call, Evidence, Inquiry, Lead, Move, Question, ResultPoint, StartPoint, Support, TermSaid, TermView, Verdict, WordLink,
} from './types'

export const LEXICAL_TOOLS = ['uses_by_work', 'cooccurrence', 'lexical_field', 'sort_uses']

export const VERDICTS = {
  confirmed: 'confirmée',
  partly: 'confirmée en partie',
  refuted: 'réfutée',
  open: 'ouverte',
} as const

// The typology of the dissect skill (dec-query-typology-graph)
export const QUESTION_TYPES: Record<number, string> = {
  1: 'localiser un passage ou un fait',
  2: 'définir un terme',
  3: 'qualifier une notion',
  4: 'suivre une notion d’une œuvre à l’autre',
  5: 'mettre deux notions en rapport',
  6: 'suivre une image',
  7: 'reconstruire un problème ou un argument',
  8: 'confronter à un autre auteur',
  9: 'transposer dans les termes de l’auteur',
}

const MOVES: Record<Move['kind'], string> = {
  astonishment: 'Compte rendu',
  answers: 'Réponse',
  tension: 'Tension relevée',
  links: 'Rapprochement',
  raises: 'Nouvelle question',
  reshapes: 'Question remaniée',
  sets_aside: 'Mise à l’écart',
}
const STATUSES: Record<string, string> = {
  merged: 'fusionnée avec une autre',
  redirected: 'réorientée',
  split: 'divisée',
  dropped: 'abandonnée',
}

export const key = (term: string) => term.replace(/[’‘ʼ]/g, "'").trim().toLowerCase()
/** French spacing: no line may start with » or ? nor end with «. For display only. */
export const fr = (text: string) => text.replace(/« /g, '«\u00a0').replace(/ (?=[»?!;:])/g, '\u00a0')

const unique = <T,>(items: T[]) => [...new Set(items)]

export function termsOf(call: Pick<Call, 'arguments'>): string[] {
  return [call.arguments.term, ...(call.arguments.terms ?? [])].filter((t): t is string => !!t)
}

function build(inquiry: Inquiry) {
  const { trace } = inquiry
  const byId = <T extends { id: string }>(items: T[]) => new Map(items.map((i) => [i.id, i]))
  const above = new Map<string, string[]>()
  const rests = (m: Move) => [
    ...(m.rests_on ?? []),
    ...(m.verdicts ?? []).flatMap((v) => v.rests_on ?? []),
  ]
  for (const m of trace.moves)
    for (const s of rests(m))
      if (typeof s === 'string') above.set(s, unique([...(above.get(s) ?? []), m.id]))
  return {
    questions: byId(trace.questions),
    calls: byId(trace.calls),
    moves: byId(trace.moves),
    relations: byId(trace.relations),
    /** Moves that rest on a move or a relation. */
    above,
    cited: new Set((trace.answer?.citations ?? []).map((c) => c.passage)),
  }
}
type Index = ReturnType<typeof build>
const indexes = new WeakMap<Inquiry, Index>()
export function index(inquiry: Inquiry): Index {
  const known = indexes.get(inquiry)
  if (known) return known
  const made = build(inquiry)
  indexes.set(inquiry, made)
  return made
}

export function branch(inquiry: Inquiry, id: string): Question[] {
  const { questions } = index(inquiry)
  const out: Question[] = []
  for (let q = questions.get(id); q && !out.includes(q); q = questions.get(q.parent ?? ''))
    out.unshift(q)
  return out
}

const isEvidence = (support: Support): support is Evidence => typeof support !== 'string' && 'passage' in support

/** The work a question is about, unless its own words name it. */
export function workOf(inquiry: Inquiry, question: Question): { title: string; year: number | null } | null {
  const title = question.work && inquiry.works[question.work]
  if (!title || question.text.includes(title)) return null
  const met = Object.values(inquiry.passages).find((p) => p.work_id === question.work)
  return { title, year: met?.work_year ?? null }
}

/** What the agent wrote, and the passages given beside it as support (see `cutAtPassages`). */
export interface Note {
  note: string
  on: string[]
}
export function noteOf(move: Move): Note {
  const supports = [...(move.rests_on ?? []), ...(move.verdicts ?? []).flatMap((v) => v.rests_on ?? [])]
  const named = supports.filter(isEvidence).map((s) => s.passage)
  return { note: move.note, on: unique([...named, ...(move.passages ?? [])]) }
}

/** Words a call takes from earlier lexical answers: named by the agent, or noted by the server. */
export interface Taken extends WordLink {
  source: 'declared' | 'recorded' | 'recomputed'
}
export function wordsTaken(inquiry: Inquiry, call: Call): Taken[] {
  const noted = inquiry.computed.words_taken_up[call.id]
  const all: Taken[] = [
    ...(call.from_words ?? []).map((w) => ({ ...w, source: 'declared' as const })),
    ...(noted?.words ?? []).map((w) => ({ ...w, source: noted!.source })),
  ]
  // « théorie » and « relativité » add nothing beside « théorie de la relativité », same call
  return all.filter(
    (w) =>
      w.source === 'declared' ||
      !all.some(
        (o) => o !== w && o.call === w.call && key(o.word).split(/\s+/).includes(key(w.word)) &&
          key(o.word) !== key(w.word),
      ),
  )
}

/** Terms looked into earlier that a query says again. */
export const termsSaid = (inquiry: Inquiry, call: Call): TermSaid[] =>
  inquiry.computed.terms_said_again[call.id]?.terms ?? []

export function termsBehind(inquiry: Inquiry, callIds: string[]): string[] {
  const { calls } = index(inquiry)
  return unique(callIds.flatMap((id) => termsOf(calls.get(id)!)))
}

/** One use the agent makes of a passage: a relation noted in the text, or a quote a move rests on. */
export interface Use {
  node: string
  quote: string
  question?: string | null
}
export function usesOf(inquiry: Inquiry, passage: string): Use[] {
  const { trace } = inquiry
  const quotes = (supports: Support[] | undefined, node: string, question?: string | null) =>
    (supports ?? []).flatMap((s) =>
      isEvidence(s) && s.passage === passage ? [{ node, quote: s.quote, question }] : [],
    )
  return [
    ...trace.relations
      .filter((r) => r.passage === passage)
      .map((r) => ({ node: r.id, quote: r.quote, question: r.question })),
    ...trace.moves.flatMap((m) => [
      ...(m.verdicts ?? []).flatMap((v) => quotes(v.rests_on, m.id, v.question)),
      ...quotes(m.rests_on, m.id, m.question),
    ]),
  ]
}

function climb(inquiry: Inquiry, from: string): string[] {
  const { above, moves } = index(inquiry)
  const target = inquiry.computed.answers.q0
  const queue = [[from]]
  const seen = new Set([from])
  let settled: string[] | null = null
  while (queue.length) {
    const chain = queue.shift()!
    const last = chain[chain.length - 1]
    if (last === target) return chain
    if (!settled && moves.get(last)?.kind === 'answers') settled = chain
    for (const next of above.get(last) ?? [])
      if (!seen.has(next)) {
        seen.add(next)
        queue.push([...chain, next])
      }
  }
  return settled ?? [from]
}

export interface Step extends Note {
  id: string
  label: string
  question?: string | null
}
const judged = (m: Move, support: string | { passage: string; quote: string }) =>
  (m.verdicts ?? []).find((v) =>
    (v.rests_on ?? []).some((s) =>
      !isEvidence(s) || typeof support === 'string'
        ? s === support
        : s.passage === support.passage && s.quote === support.quote,
    ),
  )

/** What a move says of what it rests on: the note of the verdict that names it, else its own. */
function stepOf(
  inquiry: Inquiry, id: string, support: string | { passage: string; quote: string } | null,
): Step {
  const { moves, relations } = index(inquiry)
  const relation = relations.get(id)
  if (relation) {
    const ends = [relation.from?.words, relation.to.words].filter(Boolean).map((w) => `« ${w} »`)
    return {
      id,
      label: 'Relevé dans le texte',
      note: `${RELATIONS[relation.mode ?? ''] ?? RELATIONS[relation.relation] ?? relation.relation} : ${ends.join(' et ')}`,
      on: [],
      question: relation.question,
    }
  }
  const move = moves.get(id)!
  const verdict: Verdict | undefined = support ? judged(move, support) : undefined
  const last = id === inquiry.computed.answers.q0
  return {
    id,
    label: last ? 'Réponse à la question de départ' : MOVES[move.kind],
    ...noteOf(move),
    ...(verdict?.note && { note: verdict.note }),
    question: verdict?.question ?? move.question,
  }
}
const RELATIONS: Record<string, string> = {
  identite: 'Identité', analogie: 'Analogie', parente: 'Parenté', difference: 'Différence',
  opposition: 'Opposition', definition: 'Définition', posee: 'Question posée',
  recusee: 'Question récusée', affinite: 'Affinité', mentionne: 'Mention', renvoie_a: 'Renvoi',
  illustre: 'Illustration', questionne: 'Question', attribue: 'Attribution', critique: 'Critique',
}

export function doorsOf(inquiry: Inquiry, passage: string): Call[] {
  return inquiry.trace.calls.filter((c) => c.returned?.includes(passage))
}

export interface Path {
  door: Call | null
  otherDoors: Call[]
  use: Use | null
  steps: Step[]
  /** Whether the steps end on the answer to the user's question. */
  reaches: boolean
  otherUses: { quote: string; step: Step }[]
  setAside: Note[]
  /** Paragraphs of the final page that cite it, and whether they say they rest on one of the steps. */
  parts: { part: number; supported: boolean }[]
}
export function pathOf(inquiry: Inquiry, passage: string): Path {
  const { trace, computed } = inquiry
  const { calls } = index(inquiry)
  const doors = doorsOf(inquiry, passage)
  const doorOf = (use: Use) => {
    const named = trace.relations.find((r) => r.id === use.node)?.call
    return (named && calls.get(named)) || doors.find((d) => d.question === use.question)
  }
  const end = computed.answers.q0
  const ranked = usesOf(inquiry, passage)
    .map((use) => {
      const chain = climb(inquiry, use.node)
      return { use, chain, reaches: chain[chain.length - 1] === end, door: doorOf(use) }
    })
    .sort(
      (a, b) =>
        Number(b.reaches) - Number(a.reaches) ||
        Number(!!b.door) - Number(!!a.door) ||
        a.chain.length - b.chain.length,
    )
  const main = ranked[0]
  const door = main?.door ?? doors[0] ?? null
  const steps = main
    ? main.chain.map((id, i) =>
        stepOf(inquiry, id, i ? main.chain[i - 1] : { passage, quote: main.use.quote }),
      )
    : []
  const cited = (trace.answer?.citations ?? []).filter((c) => c.passage === passage)
  return {
    door,
    otherDoors: doors.filter((d) => d !== door),
    use: main?.use ?? null,
    steps,
    reaches: !!main?.reaches,
    otherUses: ranked.slice(1).map(({ use }) => ({
      quote: use.quote,
      step: stepOf(inquiry, use.node, { passage, quote: use.quote }),
    })),
    setAside: asideNotes(inquiry, passage),
    parts: unique(cited.map((c) => c.part)).map((part) => ({
      part,
      supported: (trace.answer!.parts[part].rests_on ?? []).some((id) => main?.chain.includes(id)),
    })),
  }
}

export function asideNotes(inquiry: Inquiry, passage: string): Note[] {
  return inquiry.trace.moves
    .filter((m) => m.kind === 'sets_aside' && m.passages?.includes(passage))
    .map(noteOf)
}

/** The sentences of the final page that name a passage, in Markdown. */
export function sentencesCiting(inquiry: Inquiry, passage: string): { part: number; text: string }[] {
  return (inquiry.trace.answer?.parts ?? []).flatMap((p, part) =>
    p.text
      .split(/\n+|(?<=[.!?\]»])\s+(?=[*_]*[\p{Lu}«])/u)
      .reduce<string[]>((all, piece) => {
        // « … ? » [id] : the reference belongs to the sentence before it
        if (all.length && /^[«"“][^»"”]*$/.test(all[all.length - 1])) all[all.length - 1] += ` ${piece}`
        else all.push(piece)
        return all
      }, [])
      .filter((s) => s.includes(`${passage}]`) || new RegExp(`${passage}(?![\\w])`).test(s))
      .map((text) => ({ part, text })),
  )
}

const KINDS = { passage: 'passage', result: 'résultat', conclusion: 'conclusion' } as const
/** « Part d’un passage », said of a question. */
export const startsFrom = (kind: StartPoint['kind']) => `part d’un${kind === 'conclusion' ? 'e' : ''} ${KINDS[kind]}`

export function statusOf(inquiry: Inquiry, question: Question): { text: string; refuted: boolean } | null {
  const verdict = inquiry.computed.verdicts[question.id]
  if (verdict)
    return { text: `hypothèse ${VERDICTS[verdict.verdict]}`, refuted: verdict.verdict === 'refuted' }
  const status = inquiry.computed.statuses[question.id]
  if (STATUSES[status]) return { text: STATUSES[status], refuted: false }
  return status === 'open' ? { text: 'sans réponse', refuted: false } : null
}

// --- the flow of a term -----------------------------------------------------

export type LinkKind = 'recorded' | 'declared' | 'noted'
export interface FlowNode {
  id: string
  content:
    | { type: 'word'; word: string; said?: string; own?: boolean; from: string[]; kind: LinkKind }
    | { type: 'lead'; extract: string | null; occurrences?: number; from: string[]; kind: LinkKind }
    /** What a question starts from, when it is no single word. */
    | { type: 'result'; point: ResultPoint; from: string[]; kind: LinkKind }
    | { type: 'question'; id: string }
    | { type: 'call'; tool: string; detail: string; query?: string; said: string[]; terms?: string[]; returned?: number; failed?: boolean }
    | { type: 'passage'; id: string; rank?: number }
    | ({ type: 'finding'; label: string } & Note)
}
type Content<T> = Extract<FlowNode['content'], { type: T }>
/** One later call that takes something up: what comes back, the question it serves, the call, the passages,
 *  what the agent kept of them. A tree of its own: a word that comes back three times stands in three rows. */
export interface FlowRow {
  id: string
  /** The final page cites nothing it returned. */
  aside: boolean
  nodes: FlowNode[]
  edges: { from: string; to: string; kind: LinkKind }[]
}
export interface Flow {
  asked: Call[]
  rows: FlowRow[]
  questions: string[]
  /** Whether the trace holds the final page: without it, nothing tells what is cited. */
  known: boolean
  recomputed: boolean
}
export const nodesOf = <T extends FlowNode['content']['type']>(row: FlowRow, type: T) =>
  row.nodes.filter((n): n is FlowNode & { content: Content<T> } => n.content.type === type)

const TOOL_DETAIL: Record<string, string> = {
  uses_by_work: 'par œuvre', cooccurrence: 'dans la phrase', sort_uses: 'par contexte',
}
export function toolDetail(tool: string, mode?: string): string {
  if (tool !== 'lexical_field') return TOOL_DETAIL[tool] ?? ''
  return mode === 'concept' ? 'spécificités' : 'mots voisins'
}
/** Where the window of a term shows what a tool gave. */
export function viewOf(tool: string, mode?: string): TermView {
  if (tool === 'lexical_field') return mode === 'concept' ? 'specificities' : 'neighbours'
  return tool === 'cooccurrence' ? 'associations' : tool === 'sort_uses' ? 'types' : 'uses'
}

export function leadOf(call: Call, passage: string) {
  // Each tool files its leads its own way: look for the passage wherever it stands in the answer
  const find = (value: unknown): Lead | undefined => {
    if (!value || typeof value !== 'object') return undefined
    if ('passage_id' in value && 'extract' in value && value.passage_id === passage) return value as Lead
    for (const inner of Object.values(value)) {
      const found = find(inner)
      if (found) return found
    }
    return undefined
  }
  return find(call.result)
}

function finding(inquiry: Inquiry, passage: string, question: string): Step | null {
  const uses = usesOf(inquiry, passage)
  const use = uses.find((u) => u.question === question) ?? uses[0]
  if (!use) return null
  const { relations, above } = index(inquiry)
  const taker = relations.has(use.node) ? above.get(use.node)?.[0] : undefined
  return taker
    ? stepOf(inquiry, taker, use.node)
    : stepOf(inquiry, use.node, { passage, quote: use.quote })
}

export function flowOf(inquiry: Inquiry, term: string): Flow {
  const { trace, computed } = inquiry
  const { cited, calls } = index(inquiry)
  const known = !!trace.answer
  const asked = trace.calls.filter((c) => termsOf(c).some((t) => key(t) === key(term)))
  const askedIds = new Set(asked.map((c) => c.id))
  let recomputed = false

  const rowOf = (id: string, question: string, aside: boolean) => {
    const nodes = new Map<string, FlowNode>()
    const edges: FlowRow['edges'] = []
    const add = (name: string, content: FlowNode['content']) => {
      if (!nodes.has(name)) nodes.set(name, { id: name, content })
      return name
    }
    const link = (from: string, to: string, kind: LinkKind = 'recorded') => {
      if (!edges.some((e) => e.from === from && e.to === to)) edges.push({ from, to, kind })
    }
    const why = add('question', { type: 'question', id: question })
    const back = (name: string, content: Content<'word'> | Content<'lead'> | Content<'result'>) => {
      const there = nodes.get(name)?.content
      if (there?.type === 'word') there.from = unique([...there.from, ...content.from])
      else link(add(name, content), why, content.kind)
    }
    return { add, link, back, why, row: (): FlowRow => ({ id, aside, nodes: [...nodes.values()], edges }) }
  }
  const tools = (ids: string[]) => unique(ids.filter((id) => askedIds.has(id)).map((id) => calls.get(id)!.tool))

  const later = trace.calls.flatMap((call) => {
    const words = wordsTaken(inquiry, call).filter((w) => askedIds.has(w.call))
    const leads = (computed.leads_opened[call.id] ?? []).filter((id) => askedIds.has(id))
    const again = termsSaid(inquiry, call).filter((t) => key(t.term) === key(term))
    if (!words.length && !leads.length && !again.length) return []
    const lexical = LEXICAL_TOOLS.includes(call.tool)
    const returned = call.returned ?? []
    const shown = known ? returned.filter((p) => cited.has(p)) : returned
    const aside = known && !lexical && !shown.length
    const { add, link, back, why, row } = rowOf(call.id, call.question, aside)

    for (const t of again) {
      back('term', { type: 'word', word: t.term, said: t.as, own: true, from: tools(t.calls), kind: 'noted' })
      if (computed.terms_said_again[call.id].source === 'recomputed') recomputed = true
    }
    for (const w of words) {
      const kind = w.source === 'declared' ? 'declared' : 'noted'
      back(`word:${key(w.word)}`, { type: 'word', word: w.word, said: w.as, from: tools([w.call]), kind })
      if (w.source === 'recomputed') recomputed = true
    }
    if (leads.length) {
      const lead = leads.map((id) => leadOf(calls.get(id)!, call.arguments.passage_id!)).find(Boolean)
      back('lead', {
        type: 'lead', extract: lead?.extract ?? null, occurrences: lead?.occurrences, from: tools(leads), kind: 'noted',
      })
    }
    const does = add('call', {
      type: 'call', tool: call.tool, detail: lexical ? toolDetail(call.tool, call.arguments.mode) : '',
      query: call.arguments.query,
      said: unique([...words.map((w) => w.as ?? w.word), ...again.map((t) => t.as ?? t.term)]),
      terms: lexical ? termsOf(call) : undefined,
      returned: call.tool === 'search' ? returned.length : undefined,
      failed: call.failed,
    })
    link(why, does)
    // Passages the agent drew the same thing from stand together, so that no line crosses another
    const kept = (aside ? returned : shown).map((p) => {
      const step = finding(inquiry, p, call.question)
      const notes = step
        ? [{ name: `finding:${step.id}:${step.question}`, label: step.label, note: step.note, on: step.on }]
        : asideNotes(inquiry, p).map((n) => ({ name: `aside:${n.note}`, label: 'Mise à l’écart', ...n }))
      return { p, notes, group: notes.map((n) => n.name).join('|') }
    })
    for (const group of unique(kept.map((k) => k.group)))
      for (const { p, notes } of kept.filter((k) => k.group === group)) {
        const rank = call.tool === 'search' ? returned.indexOf(p) + 1 : undefined
        link(does, add(`passage:${p}`, { type: 'passage', id: p, rank }))
        for (const { name, label, note, on } of notes) link(`passage:${p}`, add(name, { type: 'finding', label, note, on }))
      }
    return [row()]
  })
  // Questions the agent says start from a result of these calls
  const born = trace.questions.flatMap((q) => {
    const results = (computed.starts[q.id]?.points ?? []).filter((p) => p.kind === 'result').filter((p) => askedIds.has(p.call))
    if (!results.length) return []
    const { back, row } = rowOf(q.id, q.id, false)
    for (const point of results) {
      const more = { from: tools([point.call]), kind: 'declared' as const }
      if (point.word) back(`word:${key(point.word)}`, { type: 'word', word: point.word, ...more })
      else back('result', { type: 'result', point, ...more })
    }
    return [row()]
  })
  const rows = [...later.filter((r) => !r.aside), ...born, ...later.filter((r) => r.aside)]
  return { asked, rows, known, recomputed, questions: unique(rows.flatMap((r) => nodesOf(r, 'question').map((n) => n.content.id))) }
}

/** Everything before and after a node, in its row. */
export function connected(row: FlowRow, id: string): { nodes: Set<string>; edges: Set<number> } {
  const nodes = new Set<string>()
  const edges = new Set<number>()
  const walk = (at: string, forward: boolean) => {
    nodes.add(at)
    row.edges.forEach((e, i) => {
      if ((forward ? e.from : e.to) === at && !edges.has(i)) {
        edges.add(i)
        walk(forward ? e.to : e.from, forward)
      }
    })
  }
  walk(id, true)
  walk(id, false)
  return { nodes, edges }
}

/** What the interface calls an inquiry, said in the same words in the guide and on the page of use. */
export const INQUIRY =
  'Une enquête est la recherche que l’agent mène dans les livres pour répondre à une question de fond\u00a0: il divise la question, écrit pour chaque partie ce qu’il s’attend à trouver, cherche, lit, puis dit ce que les textes ont confirmé ou démenti.'
