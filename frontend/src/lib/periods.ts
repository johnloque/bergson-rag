const NAMES = ['Cette semaine', 'Ce mois-ci', 'Plus anciennes'] as const

/** The API writes its dates in universal time, without saying so once they come back from SQLite. */
const parse = (at: string) => new Date(/(Z|[+-]\d\d:?\d\d)$/.test(at) ? at : `${at}Z`)

/** A list, newest first, cut into the week (from Monday), the month and the rest; no empty period. */
export function byPeriod<T extends { created_at: string }>(items: T[], now = new Date()) {
  const monday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - ((now.getDay() + 6) % 7))
  const first = new Date(now.getFullYear(), now.getMonth(), 1)
  const rank = (item: T) => {
    const at = parse(item.created_at)
    return at >= monday ? 0 : at >= first ? 1 : 2
  }
  return NAMES.map((name, i) => ({ name, items: items.filter((item) => rank(item) === i) })).filter(
    (period) => period.items.length > 0,
  )
}
