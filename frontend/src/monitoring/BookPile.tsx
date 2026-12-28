import type { CSSProperties } from 'react'
import type { WorkUse } from '../api/types'
import { WORKS } from '../lib/works'
import { ENOUGH, books, count, number, percent, times, type Book, type Led } from './figures'
import { Mark, Marks, Numbers, type Told } from './Marks'

const THICKNESS = 350 // px for the whole corpus
const short = (work: WorkUse) => WORKS.find((w) => w.id === work.work_id)?.short ?? work.title

/** The books lying flat. A book is as thick as its part of the corpus, and as long as it is read: at
 * the line, exactly its part. Its area is then its share of the passages read, and the blue of it the
 * passages cited, which are among them. */
export function BookPile({ works, led }: { works: WorkUse[]; led: Led }) {
  const { books: all, totals, enough } = books(works, led)
  const measured = all[0]?.part !== null
  const used = totals.read > 0
  const compared = enough.read
  const drawn = measured && used // the comparison is drawn from the first passage, and concluded on later
  const cites = led.cited > 0
  const longest = Math.max(1.6, ...(drawn ? all.map((b) => b.stages.read.ratio!) : []))
  const citedOf = (b: Book) => (b.stages.read.n ? b.stages.cited.n / b.stages.read.n : 0)
  const largest = Math.max(...all.map((b) => b.part ?? 0))
  const thick = compared || !used // otherwise nothing is drawn at the thickness of a book
  const style = { '--line': `${100 / longest}%`, '--line-cited': `${(100 / longest) * (totals.cited / (totals.read || 1))}%` } as CSSProperties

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
      <Marks label="Passages de chaque livre, comparés à sa part du corpus" className={`${used ? '' : 'is-resting'} ${drawn && totals.cited ? 'has-cited-line' : ''} ${compared ? '' : 'is-few'}`} style={style}>
        <div className="pile-row pile-heads">
          <p className="pile-key">
            {thick && measured ? (used ? 'L’épaisseur suit la part du corpus.' : 'L’épaisseur d’un livre est sa part du corpus.') : used ? 'Un carré est un passage.' : ''}
          </p>
          {used && (
            <>
              <h3 className="pile-corpus-head">{measured && <><i className="pile-part" />Dans le corpus</>}</h3>
              <h3><i className="pile-book" />Lus</h3>
              <h3>{cites && <><i className="pile-cited" />Cités</>}</h3>
              <p className="pile-says">Lu : son texte a été donné à l’agent, par une recherche ou en l’ouvrant. {cites ? 'Cité : il est aussi dans la réponse finale.' : 'Citations non enregistrées pour ces enquêtes.'}</p>
            </>
          )}
        </div>
        {all.map((book) => {
          const { read, cited } = book.stages
          const row = { '--thick': `${thick ? Math.max(24, (book.part ?? 1 / 8) * THICKNESS) : 30}px` } as CSSProperties
          return (
            <Mark
              key={book.work.work_id}
              className="pile-row"
              style={row}
              told={used ? told(book) : [count(book.work.passages ?? 0, 'passage'), short(book.work), ...(book.part ? [`${percent(book.part)} du corpus`] : [])]}
            >
              <p className="pile-title"><cite>{short(book.work)}</cite> <span>{book.work.year}</span></p>
              {used ? (
                <>
                  <span className="pile-corpus">
                    {measured && <><span className="pile-n">{percent(book.part!)}</span><span className="pile-track"><i className="pile-part" style={{ width: `${(100 * book.part!) / largest}%` }} /></span></>}
                  </span>
                  <span className="pile-n">{number(read.n)}</span>
                  <span className="pile-n is-cited">{cites && number(cited.n)}</span>
                  <span className="pile-uses">
                    {drawn && <span className="pile-shelf">
                      <span className="pile-lack" />
                      <span className="pile-book" style={{ width: `${(100 * read.ratio!) / longest}%` }}>
                        {cited.n > 0 && <span className="pile-cited" style={{ width: `${100 * citedOf(book)}%` }} />}
                      </span>
                    </span>}
                    {!compared && totals.read <= 400 && <span className="pile-units">
                      {Array.from({ length: read.n }, (_, i) => <i key={i} className={i < cited.n ? 'pile-cited' : 'pile-book'} />)}
                    </span>}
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
            <span className="pile-corpus" />
            <strong className="pile-n">{number(totals.read)}</strong>
            <strong className="pile-n">{cites && number(totals.cited)}</strong>
          </div>
        )}
      </Marks>
      {drawn && (
        <figcaption className="pile-legend">
          <span><i className="pile-line" /> trait plein : le livre est lu autant que sa part du corpus</span>
          {totals.cited > 0 && <span><i className="pile-line is-cited" /> pointillé : il est cité autant que sa part</span>}
          <span><i className="pile-lack" /> ce qui manque pour atteindre le trait plein</span>
        </figcaption>
      )}
      {!measured && <figcaption className="pile-legend">Le texte préparé des livres est introuvable : leur part du corpus n’est pas connue, seuls les nombres sont donnés.</figcaption>}
      {used && measured && !compared && (
        <figcaption className="pile-legend">Un écart ne dit quelque chose de l’agent qu’à partir de {ENOUGH.inquiries} enquêtes et de {ENOUGH.passages} passages lus.</figcaption>
      )}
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
