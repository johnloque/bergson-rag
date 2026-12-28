// The arithmetic and the wording of the figures of /suivi. Pure functions.

import type { Bounds, DayActivity, Monitoring, WorkUse } from '../api/types'

/** Under these numbers the books are not compared. A share of a few passages says little, and a few
 * inquiries tell what was asked, not what the agent does. */
export const ENOUGH = { passages: 50, inquiries: 10 }

export const STAGES = ['read', 'cited'] as const
export type Stage = (typeof STAGES)[number]
/** The inquiries that recorded each stage. */
export type Led = Record<Stage, number>

export const sum = (values: number[]) => values.reduce((a, b) => a + b, 0)

export function median(values: number[]): number | null {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  const half = sorted.length >> 1
  return sorted.length % 2 ? sorted[half] : (sorted[half - 1] + sorted[half]) / 2
}

const decimal = (digits: number) => new Intl.NumberFormat('fr-FR', { minimumFractionDigits: digits, maximumFractionDigits: digits })
const ONE = decimal(1)
const TWO = decimal(2)

export const number = (n: number) => n.toLocaleString('fr-FR')
export const count = (n: number, one: string, many = `${one}s`) => `${number(n)} ${n < 2 ? one : many}`
export const percent = (share: number) => (share > 0 && share < 0.01 ? 'moins de 1 %' : `${Math.round(share * 100)} %`)
export const times = (ratio: number) => `${ONE.format(ratio)} fois`
export const dollars = (cost: number) => (cost > 0 && cost < 0.01 ? 'moins de 0,01 $' : `${TWO.format(cost)} $`)

export function duration(seconds: number): string {
  const s = Math.round(seconds)
  if (s < 60) return `${s} s`
  if (s < 3600) return s % 60 ? `${Math.floor(s / 60)} min ${s % 60} s` : `${s / 60} min`
  const minutes = Math.round(s / 60)
  return minutes % 60 ? `${Math.floor(minutes / 60)} h ${minutes % 60} min` : `${minutes / 60} h`
}
export const milliseconds = (ms: number) =>
  ms < 1000 ? `${Math.round(ms)} ms` : ms < 60000 ? `${ONE.format(ms / 1000)} s` : duration(ms / 1000)

export interface Book {
  work: WorkUse
  /** Its share of the passages of the corpus. */
  part: number | null
  /** Per stage, its share of the passages there, and how many times its part of the corpus that is. */
  stages: Record<Stage, { n: number; share: number; ratio: number | null }>
}

/** Each book against its part of the corpus, the passages of each stage, and whether they are enough
 * to compare. */
export function books(works: WorkUse[], led: Led): { books: Book[]; totals: Record<Stage, number>; enough: Record<Stage, boolean> } {
  const measured = works.every((w) => w.passages !== null)
  const corpus = sum(works.map((w) => w.passages ?? 0))
  const totals = { read: sum(works.map((w) => w.read)), cited: sum(works.map((w) => w.cited)) }
  const enough = (stage: Stage) => measured && totals[stage] >= ENOUGH.passages && led[stage] >= ENOUGH.inquiries
  return {
    totals,
    enough: { read: enough('read'), cited: enough('cited') },
    books: works.map((work) => {
      const part = measured && corpus ? work.passages! / corpus : null
      const at = (stage: Stage) => {
        const share = totals[stage] ? work[stage] / totals[stage] : 0
        return { n: work[stage], share, ratio: part && totals[stage] ? share / part : null }
      }
      return { work, part, stages: { read: at('read'), cited: at('cited') } }
    }),
  }
}

/** The books most behind and most ahead of their part, among the passages cited if they are enough,
 * else among those read. A book within a third of its part is not worth a remark. */
export function gaps(works: WorkUse[], led: Led): { stage: Stage; total: number; behind: Book | null; ahead: Book | null } | null {
  const { books: all, totals, enough } = books(works, led)
  const stage = (['cited', 'read'] as const).find((s) => enough[s])
  if (!stage) return null
  const ranked = [...all].sort((a, b) => a.stages[stage].ratio! - b.stages[stage].ratio!)
  const [last, first] = [ranked[0], ranked[ranked.length - 1]]
  return {
    stage,
    total: totals[stage],
    behind: last.stages[stage].ratio! < 2 / 3 ? last : null,
    ahead: first.stages[stage].ratio! > 1.5 ? first : null,
  }
}

export interface Period extends Omit<DayActivity, 'day'> { start: Date; name: string }
export type Step = 'day' | 'week' | 'month'

const LONGEST = 62 // columns that stay wide enough to be aimed at
const SHORTEST = 14
const DAY = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
const LONG = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' })
const MONTH = new Intl.DateTimeFormat('fr-FR', { month: 'long', year: 'numeric' })

/** Noon, so that a change of hour never moves the day. */
export const dayOf = (iso: string) => new Date(`${iso}T12:00:00`)
export const longDate = (date: Date) => LONG.format(date).replace(/^1 /, '1ᵉʳ ')

function startOf(date: Date, step: Step): Date {
  const start = new Date(date)
  if (step === 'week') start.setDate(start.getDate() - ((start.getDay() + 6) % 7))
  if (step === 'month') start.setDate(1)
  return start
}
function next(date: Date, step: Step): Date {
  const after = new Date(date)
  if (step === 'month') after.setMonth(after.getMonth() + 1)
  else after.setDate(after.getDate() + (step === 'week' ? 7 : 1))
  return after
}

/** One column a day, from the first day asked to the last, or up to today; weeks, then months, when
 * the days would be too many to read. */
export function periods(activity: DayActivity[], today: string, { since, until }: Bounds = {}): { step: Step; periods: Period[] } {
  const end = dayOf(until && until < today ? until : today)
  const earliest = new Date(end)
  earliest.setDate(earliest.getDate() - SHORTEST + 1)
  const first = activity.length ? dayOf(activity[0].day) : end
  const from = since ? dayOf(since) : first < earliest ? first : earliest
  const days = Math.round((end.getTime() - from.getTime()) / 86_400_000) + 1
  const step: Step = days <= LONGEST ? 'day' : days <= LONGEST * 7 ? 'week' : 'month'
  const out: Period[] = []
  for (let start = startOf(from, step); start <= end; start = next(start, step)) {
    const name = step === 'day' ? DAY.format(start) : step === 'week' ? `semaine du ${longDate(start)}` : MONTH.format(start)
    out.push({ start, name, conversations: 0, messages: 0, inquiries: 0 })
  }
  let at = 0
  for (const { day, ...counts } of activity) {
    const date = dayOf(day)
    while (at + 1 < out.length && out[at + 1].start <= date) at++
    out[at].conversations += counts.conversations
    out[at].messages += counts.messages
    out[at].inquiries += counts.inquiries
  }
  return { step, periods: out }
}

/** Round steps from zero that cover `max`, some four of them. */
export function ticks(max: number, steps: number[]): number[] {
  const step = steps.find((s) => max / s <= 5) ?? Math.ceil(max / 5)
  return Array.from({ length: Math.max(1, Math.ceil(max / step)) + 1 }, (_, i) => i * step)
}

/** Nothing kept at all, whatever the period. */
export const isEmpty = (m: Monitoring) => m.first_day === null

const written = (date: Date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
/** The first of the `days` days that end today. */
export function daysBefore(today: string, days: number): string {
  const date = dayOf(today)
  date.setDate(date.getDate() - days + 1)
  return written(date)
}
/** A day written in an address, if it is one. */
export function dayIn(text: string | null): string | undefined {
  return text && /^\d{4}-\d\d-\d\d$/.test(text) && !Number.isNaN(dayOf(text).getTime()) && written(dayOf(text)) === text ? text : undefined
}
