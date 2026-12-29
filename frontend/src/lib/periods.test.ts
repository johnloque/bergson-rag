import { expect, it } from 'vitest'
import { byPeriod } from './periods'

const at = (created_at: string) => ({ created_at })
const names = (dates: string[], now: Date) =>
  byPeriod(dates.map(at), now).map((p) => [p.name, p.items.map((i) => i.created_at)])

it('cuts the list at Monday and at the first of the month, and leaves out the empty periods', () => {
  const tuesday = new Date(2026, 11, 29, 15)
  expect(names(['2026-12-28T12:00:00', '2026-12-27T12:00:00', '2026-11-30T12:00:00'], tuesday)).toEqual([
    ['Cette semaine', ['2026-12-28T12:00:00']],
    ['Ce mois-ci', ['2026-12-27T12:00:00']],
    ['Plus anciennes', ['2026-11-30T12:00:00']],
  ])
  expect(names(['2026-12-29T12:00:00Z'], tuesday)).toHaveLength(1)
  expect(names([], tuesday)).toEqual([])
})

it('keeps in the week its days of the month before, and counts Sunday as its last day', () => {
  expect(names(['2026-11-30T12:00:00'], new Date(2026, 11, 2))[0][0]).toBe('Cette semaine')
  expect(names(['2026-12-21T12:00:00'], new Date(2026, 11, 27))[0][0]).toBe('Cette semaine')
})
