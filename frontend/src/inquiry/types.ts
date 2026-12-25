// The trace as the server stores it (docs/components/architecture.md, "Trace of a reasoning").
// Optional means "not recorded": older traces lack these fields, which does not say "none".

export type VerdictValue = 'confirmed' | 'partly' | 'refuted' | 'open'

export interface Evidence {
  passage: string
  quote: string
}
export type Support = string | Evidence

export interface Question {
  id: string
  parent: string | null
  text: string
  kind: 'question' | 'counter_check'
  type?: number
  work?: string
  origin?: 'skeleton' | 'reading'
  hypothesis?: string
  /** Name of `hypothesis` before 2026-12-24. */
  expects?: string
  from_leads?: { passage: string; call: string }[]
}

export interface WordLink {
  word: string
  call: string
  /** The inflected form said again, when it differs from the word returned. */
  as?: string
}

export interface TermSaid {
  term: string
  calls: string[]
  as?: string
}

export interface CountedWord {
  word: string
  total: number
  inside: number
  expected: number
  passages: number
  z: number
}

export interface LexicalResult {
  mode?: 'term' | 'concept'
  passages?: number
  found?: number
  occurrences?: number
  neighbours?: { word: string; similarity: number; total?: number }[]
  groups?: { words?: CountedWord[]; also?: string[]; central?: Lead[]; drawn?: Lead[] }[]
  alone?: CountedWord[]
  expressions?: CountedWord[]
  works?: WorkCount[] | Record<string, number>
  absent_from?: string[]
}
export interface Lead {
  passage_id: string
  extract: string
  occurrences?: number
}
export interface WorkCount {
  work_id: string
  occurrences: number
  per_10000_words: number
  passages: number
  leads?: Lead[]
}

export interface Call {
  id: string
  question: string
  tool: string
  arguments: {
    query?: string
    term?: string
    terms?: string[]
    mode?: string
    passage_id?: string
    start_word?: number
    work_ids?: string[] | null
  }
  returned: string[] | null
  leads?: string[]
  looking_for?: string
  from_words?: WordLink[]
  result?: LexicalResult
  failed?: boolean
}

export interface Relation {
  id: string
  relation: string
  mode?: string | null
  from?: { words?: string | null } | null
  to: { words?: string | null }
  passage: string
  quote: string
  question: string
  call?: string | null
}

export interface Verdict {
  question: string
  verdict: VerdictValue
  note?: string | null
  rests_on?: Support[]
}

export interface Move {
  id: string
  kind: 'astonishment' | 'raises' | 'tension' | 'links' | 'answers' | 'reshapes' | 'sets_aside'
  note: string
  rests_on?: Support[]
  question?: string | null
  creates?: string | null
  action?: 'merge' | 'redirect' | 'split' | 'drop' | null
  questions?: string[]
  passages?: string[]
  works?: string[]
  verdicts?: Verdict[]
}

export interface Citation {
  part: number
  passage: string
  quote?: string
}

export interface Trace {
  trace_id: string
  format?: number
  question: string
  agent?: string | null
  created: string
  questions: Question[]
  calls: Call[]
  relations: Relation[]
  moves: Move[]
  stop?: { reason: 'natural' | 'limit'; note: string } | null
  answer?: {
    passages: string[]
    parts: { text: string; rests_on?: string[] }[]
    citations: Citation[]
  } | null
}

/** What the API works out beside the trace (src/trace/view.py). */
export interface Computed {
  state: 'answered' | 'closed' | 'unfinished'
  statuses: Record<string, string>
  verdicts: Record<string, { verdict: VerdictValue; move: string }>
  answers: Record<string, string>
  words_taken_up: Record<string, { source: 'recorded' | 'recomputed'; words: WordLink[] }>
  /** Terms put to earlier lexical calls that a query says again. */
  terms_said_again: Record<string, { source: 'recorded' | 'recomputed'; terms: TermSaid[] }>
  leads_opened: Record<string, string[]>
  terms: { term: string; calls: string[]; forms: string[] }[]
}

export interface PassageRef {
  work_id: string
  work_title: string
  work_year: number | null
  text_title: string | null
  text_year: number | null
  pages: string | null
}

export interface Inquiry {
  trace: Trace
  computed: Computed
  passages: Record<string, PassageRef>
  works: Record<string, string>
  passages_available: boolean
}

/** The analyses of a term that a reader may ask for when the trace holds none. */
export type Analysis = 'specificities' | 'neighbours' | 'uses'
export type Analysed = Pick<Call, 'tool' | 'arguments' | 'result'>

export interface PassageText {
  passage_id: string
  text: string
  marks: { kind: 'answer' | 'inquiry'; start: number; end: number }[]
}

/** What a click asks the host to show. The components never navigate nor fetch by themselves. */
export type Target =
  | { kind: 'passage'; id: string }
  | { kind: 'term'; term: string }
  | { kind: 'questions'; ids: string[]; reason?: string }

export type OnOpen = (target: Target) => void
