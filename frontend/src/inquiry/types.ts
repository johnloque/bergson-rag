// The trace as the server stores it (docs/components/architecture.md, "Trace of a reasoning").
// Optional means "not recorded": older traces lack these fields, which does not say "none".

export type VerdictValue = 'confirmed' | 'partly' | 'refuted' | 'open'

export interface Evidence {
  passage: string
  quote: string
}
export type Support = string | Evidence | ResultRef

export interface Question {
  id: string
  parent: string | null
  text: string
  kind: 'question' | 'counter_check'
  type?: number
  work?: string
  hypothesis?: string
  /** Name of `hypothesis` before 2026-12-24. */
  expects?: string
}

/** A result of a lexical tool that a question starts from: a word, the uses in a work, a group, or the whole. */
export interface ResultRef {
  call: string
  word?: string
  work?: string
  group?: number
}
export type ResultPoint = ResultRef & {
  kind: 'result'
  /** Absent when the call belongs to an earlier message of the thread. */
  tool?: string
  mode?: string
  terms?: string[]
  /** Uses in the work or the group; for a whole result, the works counted. */
  count?: number
  total?: number
}
export type StartPoint =
  | { kind: 'passage'; passage: string; quote?: string }
  | ResultPoint
  | { kind: 'conclusion'; move: string; of?: Move['kind']; note?: string; on?: string[]; question?: string }
/** What a question starts from (src/trace/starts.py): one point since format 3, sometimes several before. */
export interface Start {
  note: string
  points: StartPoint[]
  /** Other questions that start from the same thing. */
  shared?: string[]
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
  /** Of words (lexical_field) or of uses (sort_uses). */
  groups?: UseGroup[]
  alone?: CountedWord[]
  expressions?: CountedWord[]
  works?: WorkCount[] | Record<string, number>
  absent_from?: string[]
  /** cooccurrence: the words tied to one term, or every pair of several terms. */
  partners?: Partner[]
  pairs?: TermPair[]
  /** sort_uses: `silhouette` tells how clear the cut is, to be read against the same cut without groups. */
  silhouette?: number | null
  silhouette_without_groups?: number | null
  contexts?: Lead[]
}
/** Sentences that hold both words, against what chance would give. */
export interface Association {
  shared: number
  expected: number
  /** Null when a term has too few sentences to judge; negative when they meet less than by chance. */
  g2: number | null
  fragile?: boolean
  by_work?: { work_id: string; shared: number; expected: number }[]
}
export interface Partner extends Association {
  word: string
  lead?: Lead
}
export interface TermPair extends Association {
  terms: string[]
  leads?: Lead[]
}
export interface UseGroup {
  words?: CountedWord[]
  also?: string[]
  occurrences?: number
  works?: Record<string, number>
  forms?: Record<string, number>
  central?: Lead[]
  drawn?: Lead[]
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
  /** Per question; one left out did not record what it starts from. */
  starts: Record<string, Start>
  /** Per query that nearly repeats a passage the inquiry had not met, that passage. */
  near_copies: Record<string, string>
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
export type Analysis = 'specificities' | 'neighbours' | 'uses' | 'associations'
export type TermView = Analysis | 'types'
export type Analysed = Pick<Call, 'tool' | 'arguments' | 'result'> & {
  /** References the inquiry does not hold, when the analysis was made for the reader. */
  passages?: Record<string, PassageRef>
}

export interface PassageText {
  passage_id: string
  text: string
  marks: { kind: 'answer' | 'inquiry'; start: number; end: number }[]
}

/** What a click asks the host to show. The components never navigate nor fetch by themselves. */
export type Target =
  | { kind: 'passage'; id: string }
  /** `view`: the analysis to show first. */
  | { kind: 'term'; term: string; view?: TermView }
  | { kind: 'questions'; ids: string[]; reason?: string }

export type OnOpen = (target: Target) => void
