import { useState } from 'react'
import { Cite } from './bits'
import { fr, key, termsOf } from './model'
import type { Analysed, Association, CountedWord, Inquiry, Lead, OnOpen, WorkCount } from './types'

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
        Calculé sur les {result.passages} passages où figure «&nbsp;{termsOf(call).join(' », « ')}&nbsp;».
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
        {also.length > 0 && `, et ${also.length} sans compte : ${also.join(', ')}`}. La surreprésentation tient compte de
        l’écart au nombre attendu et de la quantité d’occurrences. Chaque liste a sa propre échelle.
      </p>
    </>
  )
}

export function Neighbours({ call }: { call: Analysed }) {
  if (!call.result) return null
  if (!call.result.neighbours?.length) return <Nothing />
  return (
    <>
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
        {result.occurrences} emplois dans {result.passages} passages.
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

/** A few words around a use; it opens the passage when the inquiry holds it. */
function Extract({ inquiry, call, lead, onOpen }: { inquiry: Inquiry; call: Analysed; lead: Lead; onOpen: OnOpen }) {
  const here = lead.passage_id in inquiry.passages
  return (
    <p className="inq-extract">
      … {fr(lead.extract)} …{' '}
      <Cite passages={{ ...call.passages, ...inquiry.passages }} passage={lead.passage_id} onOpen={here ? onOpen : undefined} />
    </p>
  )
}

const count = (n: number, one: string, many = `${one}s`) => `${number(n)} ${n >= 2 ? many : one}`

function Link({ inquiry, call, name, link, leads, onOpen }: {
  inquiry: Inquiry
  call: Analysed
  name: string
  link: Association
  leads: Lead[]
  onOpen: OnOpen
}) {
  return (
    <div className="inq-item">
      <strong>{name}</strong>
      <div>
        {count(link.shared, 'phrase commune', 'phrases communes')}
        <div className="inq-small">
          <div>{count(link.expected, 'attendue')} par hasard</div>
          {link.g2 === null && <div>trop peu de phrases pour juger</div>}
          {link.g2 !== null && link.g2 < 0 && <div>moins souvent que par hasard</div>}
          {link.fragile && link.g2 !== null && <div>lien fragile : peu de phrases</div>}
          {(link.by_work ?? []).map((w) => (
            <div key={w.work_id}>
              <em>{inquiry.works[w.work_id] ?? w.work_id}</em> : {w.shared} pour {number(w.expected)}
            </div>
          ))}
        </div>
      </div>
      <div>{leads.map((l) => <Extract key={l.passage_id} inquiry={inquiry} call={call} lead={l} onOpen={onOpen} />)}</div>
    </div>
  )
}

/** Words that share sentences with the term, or the pairs of the terms asked together. */
export function Associations({ inquiry, call, term, onOpen }: { inquiry: Inquiry; call: Analysed; term: string; onOpen: OnOpen }) {
  const { partners = [], pairs = [] } = call.result ?? {}
  const own = pairs.filter((p) => p.terms.some((t) => key(t) === key(term)))
  if (!partners.length && !own.length) return <Nothing />
  const props = { inquiry, call, onOpen }
  return (
    <>
      {partners.map((p) => <Link key={p.word} {...props} name={p.word} link={p} leads={p.lead ? [p.lead] : []} />)}
      {own.map((p) => (
        <Link
          key={p.terms.join()}
          {...props}
          name={`avec ${p.terms.filter((t) => key(t) !== key(term)).join(', ')}`}
          link={p}
          leads={p.leads ?? []}
        />
      ))}
    </>
  )
}

const counts = (of: Record<string, number> = {}) => Object.entries(of).sort((a, b) => b[1] - a[1])

/** The groups as the tool made them, unnamed, after the figure that says what they are worth. */
export function SortedUses({ inquiry, call, onOpen }: { inquiry: Inquiry; call: Analysed; onOpen: OnOpen }) {
  const result = call.result
  if (!result) return null
  const { groups = [], contexts = [], silhouette: clear, silhouette_without_groups: chance } = result
  if (!groups.length && !contexts.length) return <Nothing />
  const extract = (l: Lead) => <Extract key={l.passage_id + l.extract} inquiry={inquiry} call={call} lead={l} onOpen={onOpen} />
  if (!groups.length)
    return (
      <>
        <p>{result.occurrences} emplois, que l’outil n’a pas rangés en groupes. En voici quelques-uns.</p>
        {contexts.map(extract)}
      </>
    )
  const three = (x: number) => x.toFixed(3).replace('.', ',')
  return (
    <>
      <p>
        {result.occurrences} emplois, rangés en {groups.length} groupes.
        {typeof clear === 'number' && typeof chance === 'number' && (
          <>
            {' '}
            <strong>Netteté : {three(clear)}, contre {three(chance)} pour un ensemble sans groupes.</strong>{' '}
            {clear <= chance
              ? 'Le découpage n’est pas plus net : ces groupes ne veulent peut-être rien dire.'
              : 'Plus l’écart est petit, moins ces groupes comptent.'}
          </>
        )}
      </p>
      {groups.map((g, i) => (
        <div className="inq-item" key={i}>
          <strong>Groupe {i + 1}</strong>
          <div>
            {count(g.occurrences ?? 0, 'emploi')}
            <div className="inq-small">
              {counts(g.works).map(([id, n]) => <div key={id}><em>{inquiry.works[id] ?? id}</em> : {n}</div>)}
              {counts(g.forms).map(([form, n]) => <div key={form}>«&nbsp;{form}&nbsp;» : {n}</div>)}
            </div>
          </div>
          <div>{[...(g.central ?? []), ...(g.drawn ?? [])].slice(0, 2).map(extract)}</div>
        </div>
      ))}
    </>
  )
}
