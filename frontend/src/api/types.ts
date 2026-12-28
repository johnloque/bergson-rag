// Mirrors src/api/schemas.py.

export interface ConversationSummaryOut {
  conversation_id: number
  created_at: string
  title: string | null
  first_query: string | null
}

export interface ConversationListResponse {
  conversations: ConversationSummaryOut[]
}

export interface DayActivity { day: string; conversations: number; messages: number; inquiries: number }
/** Passages of one work, each counted once per inquiry. */
export interface WorkUse {
  work_id: string
  title: string
  year: number
  /** Null when the prepared corpus is not there to be counted. */
  passages: number | null
  /** Given to the agent to read, by a search or on their own. The two others are among them. */
  read: number
  opened: number
  cited: number
}
export interface ToolUse { tool: string; calls: number; failed: number; timed: number; median_ms: number | null; p95_ms: number | null }
export type StartKind = 'passage' | 'result' | 'conclusion'
export type AnswerStatus = 'complete' | 'stopped' | 'interrupted' | 'failed' | 'running'
/** An answer of the chat; null when the cost or the time was not kept. */
export interface AnswerUse {
  conversation_id: number
  at: string
  inquiry: boolean
  status: AnswerStatus
  problem: string | null
  cost: number | null
  seconds: number | null
}

/** The first and the last day asked for, both included. */
export interface Bounds { since?: string; until?: string }

/** What Claude wrote of the figures, by section; null where it had nothing to say. */
export type Section = 'books' | 'time' | 'tools' | 'trees' | 'cost' | 'endings'
export interface FiguresComment { sections: Record<Section, string | null>; at: string; model: string; cost: number | null }
export interface CommentState { comment: FiguresComment | null; problem: string | null }

/** The use of the tool on this computer; what was not recorded is counted apart. */
export interface Monitoring {
  today: string
  /** Of all that is kept, whatever the period asked. */
  first_day: string | null
  activity: DayActivity[]
  inquiries: number
  inquiries_with_citations: number
  unreadable_traces: number
  works: WorkUse[]
  tools: ToolUse[]
  trees: {
    shapes: { questions: number; depth: number }[]
    types: Record<string, number>
    untyped: number
    counter_checks: number
    trees_with_counter_check: number
    starts: Partial<Record<StartKind, number>>
    starts_unrecorded: number
    verdicts: Partial<Record<'confirmed' | 'partly' | 'refuted' | 'open', number>>
    verdicts_unrecorded: number
  }
  answers: AnswerUse[]
  replays: number
  outcomes: Record<'finished' | 'interrupted' | 'failed' | 'running' | 'unfinished', number>
}
