import type { CSSProperties, ReactNode } from 'react'
import type { WorkUse } from '../api/types'
import { WORKS } from '../lib/works'
import { ENOUGH, STAGES, books, count, number, percent, times, type Book, type Stage } from './figures'
import { Mark, Marks, Numbers, type Told } from './Marks'

const NAMES: Record<Stage, { title: string; one: string; many: string; says: string }> = {
  found: { title: 'Trouvés', one: 'passage trouvé', many: 'passages trouvés', says: 'rendus par une recherche' },
  read: { title: 'Lus', one: 'passage lu', many: 'passages lus', says: 'rouverts un à un' },
  cited: { title: 'Cités', one: 'passage cité', many: 'passages cités', says: 'dans la réponse finale' },
}
const THICKNESS = 350 // px for the whole corpus
const short = (work: WorkUse) => WORKS.find((w) => w.id === work.work_id)?.short ?? work.title

function told(book: Book, stage: Stage, enough: boolean): Told {
  const { n, share, ratio } = book.stages[stage]
  const lines: Told = [count(n, NAMES[stage].one, NAMES[stage].many), short(book.work)]
  if (enough && ratio !== null) {
    lines.push(`${percent(share)} du total, pour ${percent(book.part!)} du corpus`)
    if (n) lines.push(`${times(ratio)} sa part`)
  }
  return lines
}

/** The books lying flat. A book is as thick as its part of the corpus, and as long as it is drawn on:
 * at the line, exactly its part. Its area is then its share of the passages. */
export function BookPile({ works, unrecorded }: { works: WorkUse[]; unrecorded: Partial<Record<Stage, string>> }) {
  const { books: all, totals } = books(works)
  const measured = all[0]?.part !== null
  const enough = (stage: Stage) => measured && totals[stage] >= ENOUGH
  const used = STAGES.some((s) => totals[s])
  const longest = Math.max(1.6, ...STAGES.filter(enough).flatMap((s) => all.map((b) => b.stages[s].ratio!)))
  const line = `${100 / longest}%`
  const compared = STAGES.some(enough)
  const thick = compared || !used // otherwise nothing is drawn at the thickness of a book
  return (
    <figure className="pile on-dark">
      <Marks label="Passages de chaque livre, comparés à sa part du corpus" className={`pile-grid ${used ? '' : 'is-resting'}`} style={{ '--line': line } as CSSProperties}>
        <div className="pile-row pile-heads">
          <p className="pile-key">
            {thick && measured ? 'L’épaisseur d’un livre est sa part du corpus.' : used && measured ? 'Un carré est un passage.' : ''}
          </p>
          {used && STAGES.map((stage) => (
            <div key={stage} className="pile-head">
              <h3>{NAMES[stage].title}</h3>
              <p>{NAMES[stage].says}</p>
            </div>
          ))}
        </div>
        {all.map((book) => (
          <div key={book.work.work_id} className="pile-row" style={{ '--thick': `${thick ? Math.max(24, (book.part ?? 1 / 8) * THICKNESS) : 30}px` } as CSSProperties}>
            <p className="pile-title">
              <cite>{short(book.work)}</cite> <span>{book.work.year}</span>
            </p>
            {used ? STAGES.map((stage) => {
              const { n, ratio } = book.stages[stage]
              if (unrecorded[stage]) return <div key={stage} className="pile-cell is-unrecorded" />
              return (
                <Mark key={stage} told={told(book, stage, enough(stage))} className={`pile-cell ${enough(stage) ? '' : 'is-few'}`}>
                  <span className="pile-n">{number(n)}</span>
                  {enough(stage) ? (
                    <span className="pile-shelf">
                      <span className="pile-lack" />
                      <span className="pile-book" style={{ width: `${(100 * ratio!) / longest}%` }} />
                    </span>
                  ) : (
                    <span className="pile-units">{totals[stage] < ENOUGH && Array.from({ length: n }, (_, i) => <i key={i} />)}</span>
                  )}
                </Mark>
              )
            }) : (
              <Mark told={[count(book.work.passages ?? 0, 'passage'), short(book.work), ...(book.part ? [`${percent(book.part)} du corpus`] : [])]} className="pile-cell">
                <span className="pile-n">{measured ? percent(book.part!) : ''}</span>
                <span className="pile-shelf"><span className="pile-book" style={{ width: '100%' }} /></span>
              </Mark>
            )}
          </div>
        ))}
        {used && (
          <div className="pile-row pile-feet">
            <span />
            {STAGES.map((stage) => (
              <p key={stage}>
                {unrecorded[stage] ?? (
                  <>
                    <strong>{number(totals[stage])}</strong> en tout.{' '}
                    {!enough(stage) && measured && (totals[stage] ? `Moins de ${ENOUGH} : trop peu pour comparer au corpus.` : '')}
                  </>
                )}
              </p>
            ))}
          </div>
        )}
      </Marks>
      {compared && (
        <figcaption className="pile-legend">
          <span><i className="pile-line" /> le trait : le livre occupe la même place ici que dans le corpus</span>
          <span><i className="pile-lack" /> en deçà : ce qui manque pour l’atteindre</span>
          <span><i className="pile-book" /> au-delà : le livre sert plus que sa part</span>
        </figcaption>
      )}
      {!measured && <figcaption className="pile-legend">Le texte préparé des livres est introuvable : leur part du corpus n’est pas connue, seuls les nombres sont donnés.</figcaption>}
      {used && (
        <Numbers
          heads={['Livre', 'Passages dans le corpus', ...STAGES.flatMap((s) => (enough(s) ? [NAMES[s].title, `${NAMES[s].title}, fois sa part`] : [NAMES[s].title]))]}
          rows={all.map((b) => [
            <><cite>{short(b.work)}</cite> <small>{b.work.year}</small></>,
            b.part === null ? 'non mesuré' : <>{number(b.work.passages!)} <small>{percent(b.part)}</small></>,
            ...STAGES.flatMap((s): ReactNode[] => {
              const { n, share, ratio } = b.stages[s]
              if (unrecorded[s]) return ['non enregistré']
              return enough(s) ? [<>{number(n)} <small>{percent(share)}</small></>, times(ratio!)] : [n]
            }),
          ])}
        />
      )}
    </figure>
  )
}
