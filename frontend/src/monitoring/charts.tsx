import type { CSSProperties, ReactNode } from 'react'
import type { AnswerUse, Bounds, DayActivity } from '../api/types'
import { count, longDate, median, number, periods, sum, ticks } from './figures'
import { Mark, Marks, Numbers } from './Marks'

const SHORT = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short' })
const MONTH = new Intl.DateTimeFormat('fr-FR', { month: 'short', year: 'numeric' })
const LANES = [
  { key: 'messages', name: 'Messages que vous avez envoyés', one: 'message' },
  { key: 'conversations', name: 'Conversations ouvertes', one: 'conversation' },
  { key: 'inquiries', name: 'Enquêtes menées par l’agent', one: 'enquête' },
] as const
const STEPS = { day: 'jour', week: 'semaine', month: 'mois' }
const NOTHING = { day: 'rien ce jour-là', week: 'rien cette semaine-là', month: 'rien ce mois-là' }

/** Three rows of columns on one line of time, each at its own scale: its highest column is labelled. */
export function Activity({ activity, today, bounds }: { activity: DayActivity[]; today: string; bounds: Bounds }) {
  const { step, periods: all } = periods(activity, today, bounds)
  const highest = Object.fromEntries(LANES.map(({ key }) => [key, Math.max(1, ...all.map((p) => p[key]))]))
  const every = Math.ceil(all.length / 6)
  return (
    <figure>
      <Marks label={`Activité par ${STEPS[step]}`} className="days" style={{ '--n': all.length } as CSSProperties}>
        {LANES.map(({ key, name }, i) => (
          <p key={key} className="days-lane" style={{ '--lane': i } as CSSProperties}>
            {name} <strong>{number(sum(all.map((p) => p[key])))}</strong>
          </p>
        ))}
        {all.map((p, at) => {
          const some = LANES.filter(({ key }) => p[key])
          return (
            <Mark
              key={p.start.getTime()}
              className="days-day"
              told={[p.name, ...(some.length ? some.map(({ key, one }) => count(p[key], one)) : [NOTHING[step]])]}
            >
              {LANES.map(({ key }) => (
                <span key={key} className="days-slot">
                  {p[key] > 0 && (
                    <span className="days-bar" style={{ height: `${(100 * p[key]) / highest[key]}%` }}>
                      {all.findIndex((q) => q[key] === highest[key]) === at && <b>{number(p[key])}</b>}
                    </span>
                  )}
                </span>
              ))}
              {(all.length - 1 - at) % every === 0 && (at >= every / 2 || at === 0) && (
                <time className={((all.length - 1 - at) / every) % 2 ? 'is-minor' : undefined}>{(step === 'month' ? MONTH : SHORT).format(p.start)}</time>
              )}
            </Mark>
          )
        })}
      </Marks>
      <Numbers
        heads={[step === 'day' ? 'Jour' : step === 'week' ? 'Semaine' : 'Mois', 'Messages', 'Conversations', 'Enquêtes']}
        rows={all.filter((p) => LANES.some(({ key }) => p[key])).reverse().map((p) => [p.name, p.messages, p.conversations, p.inquiries])}
      />
    </figure>
  )
}

/** How large and how deep the trees are: a disc gathers the trees of one size and one depth. The
 * depth goes down, as in the tree itself. */
export function TreeShapes({ shapes }: { shapes: { questions: number; depth: number }[] }) {
  const cells = new Map<string, { questions: number; depth: number; n: number }>()
  for (const { questions, depth } of shapes) {
    const known = cells.get(`${questions}/${depth}`)
    if (known) known.n++
    else cells.set(`${questions}/${depth}`, { questions, depth, n: 1 })
  }
  const all = [...cells.values()].sort((a, b) => a.depth - b.depth || a.questions - b.questions)
  const deepest = Math.max(...all.map((c) => c.depth))
  const axis = ticks(Math.max(4, ...all.map((c) => c.questions)), [1, 2, 5, 10, 20])
  const end = axis[axis.length - 1]
  const most = Math.max(...all.map((c) => c.n))
  const size = (n: number) => (most < 5 ? 12 + 5 * (n - 1) : 10 + 28 * Math.sqrt(n / most))
  return (
    <figure>
      <Marks label="Arbres selon leur nombre de sous-questions et leur profondeur" className="shapes" style={{ '--rows': deepest } as CSSProperties}>
        {Array.from({ length: deepest }, (_, i) => (
          <span key={i} className="shapes-level" style={{ '--row': i } as CSSProperties}>{i + 1}</span>
        ))}
        <div className="shapes-plot">
          {axis.map((t) => <span key={t} className="shapes-tick" style={{ left: `${(100 * t) / end}%` }}>{t}</span>)}
          {all.map((c) => (
            <Mark
              key={`${c.questions}/${c.depth}`}
              className="shapes-disc"
              told={[count(c.n, 'arbre'), count(c.questions, 'sous-question'), `sur ${count(c.depth, 'niveau', 'niveaux')}`]}
              style={{ left: `${(100 * c.questions) / end}%`, '--row': c.depth - 1, '--size': `${size(c.n)}px` } as CSSProperties}
            />
          ))}
        </div>
      </Marks>
      <p className="suivi-axis">En bas, le nombre de sous-questions ; à gauche, la profondeur, 1 quand toutes partent de la vôtre. Plus un rond est gros, plus il réunit d’arbres.</p>
      <Numbers
        heads={['Sous-questions', 'Niveaux', 'Arbres']}
        rows={[...all].sort((a, b) => a.questions - b.questions || a.depth - b.depth).map((c) => [c.questions, c.depth, c.n])}
      />
    </figure>
  )
}

export interface Part { name: ReactNode; label: string; n: number; tone: string }

/** One whole in parts: a thin bar, and beside each name its number, which the bar does not repeat. */
export function Split({ label, parts, one, many }: { label: string; parts: Part[]; one: string; many?: string }) {
  const some = parts.filter((p) => p.n > 0)
  return (
    <div className="split">
      <Marks label={label} className="split-bar">
        {some.map((p) => <Mark key={p.label} told={[count(p.n, one, many), p.label]} className={`split-part is-${p.tone}`} style={{ flexGrow: p.n }} />)}
      </Marks>
      <dl>
        {parts.map((p) => (
          <div key={p.label}>
            <dt><i className={`split-key is-${p.tone}`} />{p.name}</dt>
            <dd>{number(p.n)}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

const KINDS = [
  { inquiry: true, name: 'Avec enquête' },
  { inquiry: false, name: 'Réponse directe' },
]

/** Above, the dots of one row would cover one another. */
export const DOTS = 60
const BINS = 32

/** Each answer at its cost or its time, and the median of each kind. A dot opens its conversation;
 * when they are many, columns count them. */
export function Spread({ answers, title, value, format, steps }: {
  answers: AnswerUse[]
  title: string
  value: (a: AnswerUse) => number | null
  format: (v: number) => string
  steps: number[]
}) {
  const known = answers.filter((a) => value(a) !== null)
  const axis = ticks(Math.max(0, ...known.map((a) => value(a)!)), steps)
  const end = axis[axis.length - 1]
  const at = (v: number) => `${(100 * v) / end}%`
  return (
    <figure className="spread">
      <h3>{title}</h3>
      <Marks label={title} className="spread-plot">
        {KINDS.map(({ inquiry, name }) => {
          const mine = known.filter((a) => a.inquiry === inquiry).sort((a, b) => value(a)! - value(b)!)
          const middle = median(mine.map((a) => value(a)!))
          const crowded = mine.length > DOTS
          const bins = crowded ? Array.from({ length: BINS }, () => 0) : []
          if (crowded) for (const a of mine) bins[Math.min(BINS - 1, Math.floor((BINS * value(a)!) / end))]++
          const heaps = new Map<number, number>() // answers already at that place
          return (
            <div key={name} className="spread-row">
              <p>{name} <span>{mine.length ? `${number(mine.length)}${mine.length > 2 ? `, médiane ${format(middle!)}` : ''}` : 'aucune'}</span></p>
              <div className="spread-lane">
                {axis.map((t) => <i key={t} className="spread-grid" style={{ left: at(t) }} />)}
                {middle !== null && mine.length > 2 && <i className="spread-median" style={{ left: at(middle) }} />}
                {bins.map((n, i) => n > 0 && (
                  <Mark
                    key={i}
                    className="spread-bin"
                    told={[count(n, 'réponse'), `${name.toLowerCase()}, de ${format((i * end) / BINS)} à ${format(((i + 1) * end) / BINS)}`]}
                    style={{ left: `${(100 * i) / BINS}%`, width: `${100 / BINS}%`, '--h': n / Math.max(...bins) } as CSSProperties}
                  />
                ))}
                {!crowded && mine.map((a, i) => {
                  const place = Math.round((50 * value(a)!) / end)
                  const rank = heaps.get(place) ?? 0
                  heaps.set(place, rank + 1)
                  const off = rank % 5
                  return (
                    <Mark
                      key={i}
                      to={`/c/${a.conversation_id}`}
                      className="spread-dot"
                      told={[format(value(a)!), `${name.toLowerCase()}, ${longDate(new Date(a.at))}`, 'ouvrir la conversation']}
                      style={{ left: at(value(a)!), marginTop: (off % 2 ? 1 : -1) * Math.ceil(off / 2) * 7 }}
                    />
                  )
                })}
              </div>
            </div>
          )
        })}
        <div className="spread-axis" aria-hidden>
          {axis.map((t) => <span key={t} style={{ left: at(t) }}>{format(t)}</span>)}
        </div>
      </Marks>
    </figure>
  )
}
