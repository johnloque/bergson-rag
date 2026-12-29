import type { CSSProperties } from 'react'
import type { WorkUse } from '../api/types'
import { WORKS } from '../lib/works'
import { ENOUGH, books, count, number, percent, times, type Book, type Led } from './figures'
import { Mark, Marks, Numbers, type Told } from './Marks'

const THICKNESS = 350 // px for the whole corpus
const short = (work: WorkUse) => WORKS.find((w) => w.id === work.work_id)?.short ?? work.title

/** What one square stands for, so that no book needs more than 50. */
const unitFor = (most: number) => [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].find((unit) => most / unit <= 50) ?? Math.ceil(most / 50)
/** A book read or cited once keeps a square. */
const squares = (n: number, unit: number) => (n ? Math.max(1, Math.round(n / unit)) : 0)

/** The books lying flat, each as thick as its part of the corpus. On the left, as long as its share of
 * the passages read, with a line where that part would put it. On the right the passages themselves,
 * those cited first: they are among those read. */
export function BookPile({ works, led }: { works: WorkUse[]; led: Led }) {
  const { books: all, totals, enough } = books(works, led)
  const measured = all[0]?.part !== null
  const used = totals.read > 0
  const compared = enough.read
  const cites = led.cited > 0
  const longest = Math.max(...all.flatMap((b) => [b.stages.read.share, b.part ?? 0])) || 1
  const unit = unitFor(Math.max(...all.map((b) => b.stages.read.n)))

  function told(book: Book): Told {
    const { read, cited } = book.stages
    const against = (stage: 'read' | 'cited') => (enough[stage] && book.stages[stage].n ? `, ${times(book.stages[stage].ratio!)} sa part` : '')
    return [
      count(read.n, 'passage lu', 'passages lus') + against('read'),
      ...(cites ? [`dont ${count(cited.n, 'cité')}${against('cited')}`] : []),
      short(book.work),
      ...(measured ? [`${percent(read.share)} des passages lus, pour ${percent(book.part!)} du corpus`] : []),
    ] as Told
  }
  return (
    <figure className="pile on-dark">
      <Marks label="Passages de chaque livre, comparés à sa part du corpus" className={used ? '' : 'is-resting'}>
        <div className="pile-row pile-heads">
          <p className="pile-key">{measured && 'La hauteur d’un livre est sa part du corpus.'}</p>
          {used && (
            <>
              <h3 className="pile-share-head">Part des lectures</h3>
              <h3><i className="pile-book" />Lus</h3>
              <h3>{cites && <><i className="pile-cited" />Cités</>}</h3>
              <p className="pile-says">
                Un carré {unit === 1 ? 'est un passage' : `vaut ${number(unit)} passages`}. Lu : son texte a été donné à l’agent. {cites ? 'Cité : il est aussi dans la réponse finale.' : 'Citations non enregistrées pour ces enquêtes.'}
              </p>
            </>
          )}
        </div>
        {all.map((book) => {
          const { read, cited } = book.stages
          const quoted = squares(cited.n, unit)
          return (
            <Mark
              key={book.work.work_id}
              className="pile-row"
              style={{ '--thick': `${Math.max(24, (book.part ?? 1 / 8) * THICKNESS)}px` } as CSSProperties}
              told={used ? told(book) : [count(book.work.passages ?? 0, 'passage'), short(book.work), ...(book.part ? [`${percent(book.part)} du corpus`] : [])]}
            >
              <p className="pile-title"><cite>{short(book.work)}</cite> <span>{book.work.year}</span></p>
              {used ? (
                <>
                  <span className="pile-share">
                    <span className="pile-n">{percent(read.share)}</span>
                    <span className="pile-shelf">
                      {read.n > 0 && <span className="pile-book" style={{ width: `${(100 * read.share) / longest}%` }} />}
                      {measured && <span className="pile-due" style={{ left: `${(100 * book.part!) / longest}%` }} />}
                    </span>
                  </span>
                  <span className="pile-n">{number(read.n)}</span>
                  <span className="pile-n">{cites && number(cited.n)}</span>
                  <span className="pile-units">
                    {Array.from({ length: Math.max(quoted, squares(read.n, unit)) }, (_, i) => <i key={i} className={i < quoted ? 'pile-cited' : 'pile-book'} />)}
                  </span>
                </>
              ) : (
                <>
                  <span className="pile-n">{measured ? percent(book.part!) : ''}</span>
                  <span className="pile-shelf"><span className="pile-book" style={{ width: '100%' }} /></span>
                </>
              )}
            </Mark>
          )
        })}
        {used && (
          <div className="pile-row pile-feet">
            <p>En tout</p>
            <span className="pile-share" />
            <strong className="pile-n">{number(totals.read)}</strong>
            <strong className="pile-n">{cites && number(totals.cited)}</strong>
          </div>
        )}
      </Marks>
      {used && measured && (
        <figcaption className="pile-legend">
          <span><i className="pile-line" /> part attendue : celle du livre dans le corpus</span>
          {!compared && <span>Un écart ne dit quelque chose de l’agent qu’à partir de {ENOUGH.inquiries} enquêtes et de {ENOUGH.passages} passages lus.</span>}
        </figcaption>
      )}
      {!measured && <figcaption className="pile-legend">Le texte préparé des livres est introuvable : leur part du corpus n’est pas connue, seuls les nombres sont donnés.</figcaption>}
      {used && (
        <Numbers
          heads={[
            'Livre', 'Passages dans le corpus',
            'Lus', ...(enough.read ? ['Lus, fois sa part'] : []),
            'dont rouverts un à un',
            'dont cités', ...(enough.cited ? ['Cités, fois sa part'] : []),
          ]}
          rows={all.map(({ work, part, stages: { read, cited } }) => [
            <><cite>{short(work)}</cite> <small>{work.year}</small></>,
            part === null ? 'non mesuré' : <>{number(work.passages!)} <small>{percent(part)}</small></>,
            ...(enough.read ? [<>{number(read.n)} <small>{percent(read.share)}</small></>, times(read.ratio!)] : [read.n]),
            work.opened,
            ...(!cites ? ['non enregistré'] : enough.cited ? [<>{number(cited.n)} <small>{percent(cited.share)}</small></>, times(cited.ratio!)] : [cited.n]),
          ])}
        />
      )}
    </figure>
  )
}
