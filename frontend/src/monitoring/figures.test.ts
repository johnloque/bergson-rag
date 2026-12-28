import { describe, expect, it } from 'vitest'
import type { WorkUse } from '../api/types'
import { books, dayIn, daysBefore, dollars, duration, gaps, median, milliseconds, periods, ticks } from './figures'

const plain = (s: string) => s.replace(/\s/g, ' ')
const work = (id: string, passages: number | null, cited: number): WorkUse => ({ work_id: id, title: id, year: 1900, passages, read: 0, opened: 0, cited })
const led = (n: number) => ({ read: n, cited: n })
const day = (d: string, messages = 1) => ({ day: d, conversations: 0, messages, inquiries: 0 })

describe('the books against the corpus', () => {
  it('says how many times its part a book gets', () => {
    const { books: [a, b], totals } = books([work('a', 25, 60), work('b', 75, 60)], led(10))
    expect(totals.cited).toBe(120)
    expect([a.stages.cited.ratio, b.stages.cited.ratio]).toEqual([2, 2 / 3])
    expect(a.stages.read.ratio).toBeNull() // nothing read: no share to compare
  })
  it('names no gap with few passages or few inquiries, without the corpus, or when all stand near their part', () => {
    expect(gaps([work('a', 25, 40), work('b', 75, 1)], led(10))).toBeNull()
    expect(gaps([work('a', 25, 90), work('b', 75, 1)], led(9))).toBeNull()
    expect(gaps([work('a', 25, 90), work('b', 75, 1)], led(10))).toMatchObject({ stage: 'cited', total: 91 })
    expect(gaps([work('a', null, 90), work('b', 75, 1)], led(10))).toBeNull()
    expect(gaps([work('a', 50, 55), work('b', 50, 45)], led(10))).toMatchObject({ behind: null, ahead: null })
  })
})

describe('the time', () => {
  it('has a column a day, at least two weeks of them, up to today', () => {
    const { step, periods: all } = periods([day('2026-03-08'), day('2026-03-10', 3)], '2026-03-10')
    expect([step, all.length, all[11].messages, all[12].messages, all[13].messages]).toEqual(['day', 14, 1, 0, 3])
  })
  it('goes from the first day asked to the last', () => {
    const { periods: all } = periods([day('2026-03-03')], '2026-03-10', { since: '2026-03-01', until: '2026-03-04' })
    expect(all.map((p) => p.messages)).toEqual([0, 0, 1, 0])
    expect(daysBefore('2026-03-01', 7)).toBe('2026-02-23')
    expect(['2026-02-30', '2026-2-3', 'x', null, '2026-02-28'].map(dayIn)).toEqual([undefined, undefined, undefined, undefined, '2026-02-28'])
  })
  it('gathers weeks, then months, and loses nothing', () => {
    for (const [first, step] of [['2025-09-01', 'week'], ['2020-01-31', 'month']] as const) {
      const found = periods([day(first, 2), day('2026-02-28', 5), day('2026-03-10', 1)], '2026-03-10')
      expect(found.step).toBe(step)
      expect(found.periods.length).toBeLessThanOrEqual(76)
      expect(found.periods.reduce((n, p) => n + p.messages, 0)).toBe(8)
      expect([found.periods[0].messages, found.periods.at(-1)!.messages]).toEqual([2, 1])
    }
  })
})

describe('the wording', () => {
  it('writes durations and costs as in the chat', () => {
    expect([8.4, 60, 130, 3600, 69960].map(duration).map(plain)).toEqual(['8 s', '1 min', '2 min 10 s', '1 h', '19 h 26 min'])
    expect([2, 3222.5].map(milliseconds).map(plain)).toEqual(['2 ms', '3,2 s'])
    expect([0.004, 1.5].map(dollars).map(plain)).toEqual(['moins de 0,01 $', '1,50 $'])
  })
  it('finds the middle and the round steps', () => {
    expect([median([]), median([3, 1, 2]), median([1, 2])]).toEqual([null, 2, 1.5])
    expect(ticks(1.46, [0.2, 0.5, 1])).toEqual([0, 0.5, 1, 1.5])
    expect(ticks(0, [1])).toEqual([0, 1])
  })
})
