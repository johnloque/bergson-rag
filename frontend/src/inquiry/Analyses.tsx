import { useState } from 'react'
import { Tool } from './bits'
import { termsOf } from './model'
import type { Analysed, CountedWord, Inquiry, WorkCount } from './types'

const number = (x: number) => String(x).replace('.', ',')
const Nothing = () => <p>L’outil ne trouve rien à montrer pour ce terme.</p>

/** Words over-represented around a concept: how often they are there, against what was expected. */
export function Specificities({ call }: { call: Analysed }) {
  const [by, setBy] = useState<'z' | 'inside'>('z')
  const result = call.result
  if (!result) return null
  const words = [...(result.groups ?? []).flatMap((g) => g.words ?? []), ...(result.alone ?? [])]
  const also = (result.groups ?? []).flatMap((g) => g.also ?? [])
  if (!words.length && !result.expressions?.length) return <Nothing />
  const list = (rows: CountedWord[]) => {
    const longest = Math.max(...rows.map((w) => Math.max(w.inside, w.expected)))
    return [...rows].sort((a, b) => b[by] - a[by] || b.z - a.z).map((w) => (
      <div
        key={w.word}
        className={`inq-row ${w.passages < 3 ? 'is-few' : ''}`}
        title={`${w.inside} occurrences dans ${w.passages} passage(s), ${number(w.expected)} attendues ; ${w.total} dans le corpus`}
      >
        <span>{w.word}</span>
        <span className="inq-track">
          <span className="inq-bar" style={{ width: `${(w.inside / longest) * 100}%` }} />
          <span className="inq-expected" style={{ left: `calc(${(w.expected / longest) * 100}% - 1px)` }} />
        </span>
        <span className="inq-num">
          {w.inside} pour {number(w.expected)}
        </span>
      </div>
    ))
  }
  return (
    <>
      <p className="inq-small">
        <Tool name="lexical_field" /> compare les {result.passages} passages où figure «&nbsp;{termsOf(call).join(' », « ')}&nbsp;»
        aux autres passages des mêmes œuvres.
      </p>
      <div className="inq-sort">
        Trier par
        <button type="button" aria-pressed={by === 'z'} onClick={() => setBy('z')}>
          surreprésentation
        </button>
        <button type="button" aria-pressed={by === 'inside'} onClick={() => setBy('inside')}>
          fréquence absolue
        </button>
      </div>
      <div className="inq-legend">
        <span>
          <span className="inq-bar" />
          occurrences dans ces passages
        </span>
        <span>
          <span className="inq-expected" />
          nombre attendu
        </span>
        <span className="is-few">
          <span className="inq-bar" />
          moins de 3 passages, à prendre avec prudence
        </span>
      </div>
      {(result.expressions ?? []).length > 0 && (
        <>
          <h4>Expressions</h4>
          {list(result.expressions!)}
        </>
      )}
      <h4>Mots</h4>
      {list(words)}
      <p className="inq-small" style={{ marginTop: 14, maxWidth: 800 }}>
        L’outil a trouvé {result.found} mots. Il en rend {words.length} avec leurs comptes
        {also.length > 0 && `, et ${also.length} sans compte : ${also.join(', ')}`}. La surreprésentation (score z)
        tient compte de l’écart au nombre attendu et de la quantité d’occurrences. Chaque liste a sa propre échelle.
      </p>
    </>
  )
}

export function Neighbours({ call }: { call: Analysed }) {
  if (!call.result) return null
  if (!call.result.neighbours?.length) return <Nothing />
  return (
    <>
      <p className="inq-small">
        <Tool name="lexical_field" /> donne les mots les plus proches en français général, et non dans l’usage de
        l’auteur.
      </p>
      {(call.result.neighbours ?? []).map((n) => (
        <div className="inq-row" key={n.word}>
          <span>{n.word}</span>
          <span className="inq-track">
            <span className="inq-bar" style={{ width: `${Math.max(0, n.similarity) * 100}%` }} />
          </span>
          <span className="inq-num">{number(n.similarity)}</span>
        </div>
      ))}
    </>
  )
}

type Order = 'date' | 'occurrences' | 'per_10000_words'
const ORDERS: [Order, string][] = [
  ['date', 'date de l’œuvre'],
  ['occurrences', 'nombre d’emplois'],
  ['per_10000_words', 'fréquence pour 10 000 mots'],
]

/** The bars show the measure the works are sorted by; by date, the number of uses. */
export function UsesByWork({ inquiry, call }: { inquiry: Inquiry; call: Analysed }) {
  const [by, setBy] = useState<Order>('date')
  const result = call.result
  if (!result) return null
  if (!Array.isArray(result.works) || !result.works.length) return <Nothing />
  const shown = by === 'per_10000_words' ? by : 'occurrences'
  // The tool gives the works by date
  const works: WorkCount[] = by === 'date' ? result.works : [...result.works].sort((a, b) => b[by] - a[by])
  const most = Math.max(...works.map((w) => w[shown]))
  const name = (id: string) => inquiry.works[id] ?? id
  return (
    <>
      <p className="inq-small">
        <Tool name="uses_by_work" /> compte {result.occurrences} occurrences dans {result.passages} passages.
        {by === 'per_10000_words' && ' La fréquence tient compte de la longueur de chaque œuvre.'}
      </p>
      <div className="inq-sort">
        Trier par
        {ORDERS.map(([order, name]) => (
          <button key={order} type="button" aria-pressed={by === order} onClick={() => setBy(order)}>
            {name}
          </button>
        ))}
      </div>
      {works.map((w) => (
        <div className="inq-row" key={w.work_id} title={`${w.occurrences} emplois, ${number(w.per_10000_words)} pour 10 000 mots`}>
          <span>{name(w.work_id)}</span>
          <span className="inq-track">
            <span className="inq-bar" style={{ width: `${(w[shown] / most) * 100}%` }} />
          </span>
          <span className="inq-num">{number(w[shown])}</span>
        </div>
      ))}
      {(result.absent_from ?? []).length > 0 && (
        <p className="inq-small" style={{ marginTop: 10 }}>
          Absent de : {result.absent_from!.map(name).join(', ')}.
        </p>
      )}
    </>
  )
}
