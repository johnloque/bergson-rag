import type { ReactNode } from 'react'
import { Cite, Noted, Tool } from './bits'
import { fr, startsFrom, toolDetail, viewOf } from './model'
import type { References } from './references'
import type { OnOpen, ResultPoint, Start, StartPoint } from './types'
import './inquiry.css'

const CONCLUSIONS: Record<string, string> = {
  astonishment: 'compte rendu de lecture', tension: 'tension relevée', links: 'rapprochement', answers: 'réponse',
}
const uses = (n: number) => `${n} emploi${n > 1 ? 's' : ''}`

/** What a tool gave, in the terms of the reader: the word, the count, the group. */
export function ResultText({ point, works }: { point: ResultPoint; works: Record<string, string> }) {
  const terms = (point.terms ?? []).map((t) => `« ${t} »`).join(' et ')
  const of = point.total !== undefined ? ` sur ${point.total}` : ''
  let said: ReactNode = null
  if (point.word) return fr(`« ${point.word} »${terms && `, rendu autour de ${terms}`}`)
  if (point.work) {
    const count = point.count ?? 0
    said = <>{count ? `${uses(count)}${of}` : 'aucun emploi'} dans <em>{works[point.work] ?? point.work}</em></>
  } else if (point.group) said = `groupe ${point.group}${point.count ? `, ${uses(point.count)}${of}` : ''}`
  else if (point.tool === 'uses_by_work' && point.total !== undefined)
    said = `${uses(point.total)}${point.count ? `, dans ${point.count} livre${point.count > 1 ? 's' : ''}` : ''}`
  return <>{fr(terms)}{said && <>{terms && fr(' : ')}{said}</>}</>
}

export interface StartProps {
  start: Start
  passages: References
  works: Record<string, string>
  /** The words of a question of the inquiry. */
  asked: (id: string) => string | undefined
  onOpen?: OnOpen
  /** The results can be opened: the host holds the whole inquiry. */
  results?: boolean
  /** Beside « Je pars », the label says « D’un passage ». */
  short?: boolean
}

/** What a question starts from, what in it calls for the question, and the way to open it. */
export function StartsFrom({ start, passages, works, asked, onOpen, results, short }: StartProps) {
  const others = start.shared?.length ?? 0
  const kind = start.points[0]?.kind ?? 'conclusion'
  return (
    <div className={`inq-from is-${kind}`}>
      {start.points.map((point, i) => (
        <Point key={i} {...{ point, passages, works, asked, onOpen, results, short }} />
      ))}
      <p>
        <Noted passages={passages} text={start.note} on={start.points.flatMap((p) => (p.kind === 'passage' ? [p.passage] : []))} onOpen={onOpen} />
      </p>
      {others > 0 && (
        <p className="inq-small">
          {others > 1 ? `${others} autres questions partent` : 'Une autre question part'} du même endroit.
        </p>
      )}
    </div>
  )
}

function Point({ point, passages, works, asked, onOpen, results, short }: Omit<StartProps, 'start'> & { point: StartPoint }) {
  const label = startsFrom(point.kind).slice(short ? 5 : 0)
  const kind = <b className={`is-${point.kind}`}>{label[0].toUpperCase() + label.slice(1)}</b>
  if (point.kind === 'passage')
    return (
      <div className="inq-from-line">
        {kind} <Cite passages={passages} passage={point.passage} onOpen={onOpen} />
      </div>
    )
  if (point.kind === 'result') {
    const [term] = point.terms ?? []
    return (
      <div className="inq-from-line">
        {kind} {point.tool && <Tool name={point.tool} detail={toolDetail(point.tool, point.mode)} />}{' '}
        <span><ResultText point={point} works={works} /></span>{' '}
        {results && onOpen && term && point.tool && (
          <button type="button" className="inq-link" onClick={() => onOpen({ kind: 'term', term, view: viewOf(point.tool!, point.mode) })}>
            Ouvrir
          </button>
        )}
      </div>
    )
  }
  const question = point.question && asked(point.question)
  const what = (
    <>
      {kind} <span>{CONCLUSIONS[point.of ?? ''] ?? 'écrite plus tôt par l’agent'}{question && fr(` sur « ${question} »`)}</span>
    </>
  )
  if (!point.note) return <div className="inq-from-line">{what}</div>
  return (
    <details>
      <summary className="inq-from-line">{what} <span className="inq-link inq-unfold" /></summary>
      <p className="inq-from-text"><Noted passages={passages} text={point.note} on={point.on} onOpen={onOpen} /></p>
    </details>
  )
}

export const NoStart = () => <p className="inq-small inq-nowhere">Provenance non enregistrée</p>
