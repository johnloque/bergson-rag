// Reads an inquiry: which call brought a passage, what the agent drew from it, how a term led from
// one call to the next. Pure functions; a link is given only when the trace or the server's
// computation holds it, and says which.

import type { Call, Inquiry, Lead, Move, Question, Support, TermSaid, Verdict, WordLink } from './types'

export const LEXICAL_TOOLS = ['uses_by_work', 'cooccurrence', 'lexical_field', 'sort_uses']

export const VERDICTS = {
  confirmed: 'confirmée',
  partly: 'confirmée en partie',
  refuted: 'réfutée',
  open: 'ouverte',
} as const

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

export function pages(inquiry: Inquiry, passage: string): string {
  const found = inquiry.passages[passage]?.pages
  return found ? `p. ${found}` : 'page inconnue'
}
export const shortRef = (inquiry: Inquiry, passage: string) =>
  `${inquiry.passages[passage]?.work_year ?? passage}, ${pages(inquiry, passage)}`
export function longRef(inquiry: Inquiry, passage: string): string {
  const ref = inquiry.passages[passage]
  if (!ref) return passage
  const text = ref.text_title ? `« ${ref.text_title} » (${ref.text_year}), ` : ''
  return `${text}${ref.work_title}, ${pages(inquiry, passage)}`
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

const TOOLS: Record<string, string> = {
  search: 'Recherche', read_span: 'Lecture', lexical_field: 'Champ lexical', uses_by_work: 'Emplois',
  sort_uses: 'Tri des emplois', cooccurrence: 'Associations',
}
export const toolName = (tool: string) => TOOLS[tool] ?? tool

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
      typeof s !== 'string' && s.passage === passage ? [{ node, quote: s.quote, question }] : [],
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

export interface Step {
  id: string
  label: string
  note: string
  question?: string | null
}
const judged = (m: Move, support: string | { passage: string; quote: string }) =>
  (m.verdicts ?? []).find((v) =>
    (v.rests_on ?? []).some((s) =>
      typeof s === 'string' || typeof support === 'string'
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
      question: relation.question,
    }
  }
  const move = moves.get(id)!
  const verdict: Verdict | undefined = support ? judged(move, support) : undefined
  const last = id === inquiry.computed.answers.q0
  return {
    id,
    label: last ? 'Réponse à la question de départ' : MOVES[move.kind],
    note: verdict?.note ?? move.note,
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
  setAside: string[]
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

export function asideNotes(inquiry: Inquiry, passage: string): string[] {
  return inquiry.trace.moves
    .filter((m) => m.kind === 'sets_aside' && m.passages?.includes(passage))
    .map((m) => m.note)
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
  /** 0 question, 1 lexical tool, 2 word or lead, 3 question, 4 query, 5 tool, 6 passages, 7 finding.
   *  A lead is wide: it takes columns 2 and 3, and the question it serves stands in column 4. */
  col: number
  /** 1 when nothing it leads to is cited in the answer. */
  aside: boolean
  content:
    | { type: 'question'; id: string; aim?: string }
    | { type: 'tool'; name: string; detail: string }
    | { type: 'word'; word: string; said?: string; own?: boolean }
    | { type: 'lead'; extract: string | null; occurrences?: number }
    | { type: 'query'; text: string; said: string[]; terms?: string[] }
    | { type: 'passage'; id: string }
    | { type: 'passages'; ids: string[]; used: boolean }
    | { type: 'finding'; label: string; note: string }
}
export interface Flow {
  nodes: FlowNode[]
  edges: { from: string; to: string; kind: LinkKind }[]
  questions: string[]
  recomputed: boolean
}

const TOOL_DETAIL: Record<string, string> = {
  uses_by_work: 'par œuvre', cooccurrence: 'dans la phrase', sort_uses: 'par contexte',
}
export function toolDetail(call: Call): string {
  if (call.tool !== 'lexical_field') return TOOL_DETAIL[call.tool] ?? ''
  return call.arguments.mode === 'concept' ? 'spécificités' : 'mots voisins'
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
  const { cited } = index(inquiry)
  // Without the final page, nothing tells what is cited: no passage is set apart for it
  const known = !!trace.answer
  const asked = trace.calls.filter((c) => termsOf(c).some((t) => key(t) === key(term)))
  const askedIds = new Set(asked.map((c) => c.id))
  const nodes = new Map<string, FlowNode>()
  const edges = new Map<string, Flow['edges'][number]>()
  const served: string[] = []
  let recomputed = false
  const add = (id: string, col: number, aside: boolean, content: FlowNode['content']) => {
    if (!nodes.has(id)) nodes.set(id, { id, col, aside, content })
    return id
  }
  const link = (from: string, to: string, kind: LinkKind = 'recorded') => {
    if (!edges.has(`${from}>${to}`)) edges.set(`${from}>${to}`, { from, to, kind })
  }
  // Drawn again in the second part, rather than tied to it by lines across the whole diagram
  const toolBox = (id: string, aside: boolean) => {
    const call = index(inquiry).calls.get(id)!
    const several = termsOf(call).length
    return add(`tool:${id}:${aside}`, 1, aside, {
      type: 'tool', name: call.tool, detail: several > 1 ? `sur ${several} termes` : toolDetail(call),
    })
  }
  const source = (call: Call) => {
    const tool = toolBox(call.id, false)
    const from = `start:${call.question}`
    link(add(from, 0, false, { type: 'question', id: call.question, aim: call.looking_for }), tool)
  }
  asked.forEach(source)

  const outcome = (call: Call, from: string, aside: boolean) => {
    const returned = call.returned ?? []
    if (!aside && known) {
      returned.filter((p) => cited.has(p)).forEach((p) => {
        const rank = call.tool === 'search' ? `rang ${returned.indexOf(p) + 1}/${returned.length}` : ''
        const via = add(`via:${call.id}:${p}`, 5, false, { type: 'tool', name: call.tool, detail: rank })
        link(from, via)
        link(via, add(`passage:${p}`, 6, false, { type: 'passage', id: p }))
        const step = finding(inquiry, p, call.question)
        if (step) link(`passage:${p}`, retained(step, false))
      })
      return
    }
    const count = call.failed ? 'échec' : call.tool === 'search' ? `${returned.length} rendus` : ''
    const via = add(`via:${call.id}`, 5, aside, { type: 'tool', name: call.tool, detail: count })
    link(from, via)
    const groups = new Map<string, { step: Step | null; ids: string[] }>()
    for (const p of returned) {
      const step = finding(inquiry, p, call.question)
      const group = step ? `${step.id}:${step.question}` : `aside:${asideNotes(inquiry, p).join()}`
      groups.set(group, { step, ids: [...(groups.get(group)?.ids ?? []), p] })
    }
    for (const [name, { step, ids }] of groups) {
      const box = add(`group:${call.id}:${name}`, 6, aside, { type: 'passages', ids, used: !!step })
      link(via, box)
      if (step) link(box, retained(step, aside))
      else
        for (const note of unique(ids.flatMap((p) => asideNotes(inquiry, p))))
          link(box, add(`note:${call.id}:${note}`, 7, aside, { type: 'finding', label: 'Mise à l’écart', note }))
    }
  }
  const retained = (step: Step, aside: boolean) =>
    add(`finding:${aside}:${step.id}:${step.question}`, 7, aside, { type: 'finding', label: step.label, note: step.note })

  const later = trace.calls.flatMap((call) => {
    const words = wordsTaken(inquiry, call).filter((w) => askedIds.has(w.call))
    const leads = (computed.leads_opened[call.id] ?? []).filter((id) => askedIds.has(id))
    const again = termsSaid(inquiry, call).filter((t) => key(t.term) === key(term))
    return words.length || leads.length || again.length ? [{ call, words, leads, again }] : []
  })
  const live = ({ call }: { call: Call }) =>
    !known || LEXICAL_TOOLS.includes(call.tool) || (call.returned ?? []).some((p) => cited.has(p))
  for (const item of [...later.filter(live), ...later.filter((l) => !live(l))]) {
    const { call, words, leads, again } = item
    const aside = !live(item)
    served.push(call.question)
    const why = add(`for:${call.id}`, leads.length ? 4 : 3, aside, { type: 'question', id: call.question })
    if (leads.length) {
      const passage = call.arguments.passage_id!
      const source_ = asked.filter((c) => leads.includes(c.id))
      const lead = source_.map((c) => leadOf(c, passage)).find(Boolean)
      const box = add(`lead:${call.id}`, 2, aside, {
        type: 'lead', extract: lead?.extract ?? null, occurrences: lead?.occurrences,
      })
      source_.forEach((c) => link(toolBox(c.id, aside), box))
      link(box, why, 'noted')
      outcome(call, why, aside)
      continue
    }
    for (const w of words) {
      const id = add(`word:${aside}:${key(w.word)}`, 2, aside, { type: 'word', word: w.word, said: w.as })
      const { content } = nodes.get(id)!
      if (content.type === 'word' && !w.as) delete content.said // one query at least says it as it came
      link(toolBox(w.call, aside), id)
      link(id, why, w.source === 'declared' ? 'declared' : 'noted')
      if (w.source === 'recomputed') recomputed = true
    }
    for (const t of again) {
      const id = add(`term:${aside}`, 2, aside, { type: 'word', word: t.term, own: true })
      t.calls.filter((c) => askedIds.has(c)).forEach((c) => link(toolBox(c, aside), id))
      link(id, why, 'noted')
      if (computed.terms_said_again[call.id].source === 'recomputed') recomputed = true
    }
    const lexical = LEXICAL_TOOLS.includes(call.tool)
    const query = add(`query:${call.id}`, 4, aside, {
      type: 'query',
      text: call.arguments.query ?? termsOf(call).join(', '),
      said: unique([...words.map((w) => w.as ?? w.word), ...again.map((t) => t.as ?? t.term)]),
      terms: lexical ? termsOf(call) : undefined,
    })
    link(why, query)
    if (lexical)
      link(query, add(`via:${call.id}`, 5, aside, { type: 'tool', name: call.tool, detail: toolDetail(call) }))
    else outcome(call, query, aside)
  }
  // Questions the agent says it opened from a lead of these calls
  for (const q of trace.questions)
    for (const ref of (q.from_leads ?? []).filter((l) => askedIds.has(l.call))) {
      const lead = leadOf(index(inquiry).calls.get(ref.call)!, ref.passage)
      const box = add(`start-lead:${q.id}:${ref.passage}`, 2, false, {
        type: 'lead', extract: lead?.extract ?? null, occurrences: lead?.occurrences,
      })
      link(toolBox(ref.call, false), box)
      link(box, add(`for:${q.id}`, 4, false, { type: 'question', id: q.id }), 'declared')
      served.push(q.id)
    }
  return { nodes: [...nodes.values()], edges: [...edges.values()], questions: unique(served), recomputed }
}

/** Everything before and after a node. */
export function connected(flow: Flow, id: string): { nodes: Set<string>; edges: Set<number> } {
  const nodes = new Set<string>()
  const edges = new Set<number>()
  const walk = (at: string, forward: boolean) => {
    nodes.add(at)
    flow.edges.forEach((e, i) => {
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
