import { useCallback, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Legend, Noted, Reference, Term, Tool } from './bits'
import { connected, fr, index, key, nodesOf, termsOf, toolDetail, type Flow, type FlowNode, type FlowRow } from './model'
import { refText } from './references'
import { ResultText } from './Start'
import { toolName } from './tools'
import type { Call, Inquiry, OnOpen } from './types'

/** Height at which a line meets a box: its first line of text, or its middle when it is lower. */
const HOOK = 17

const Head = ({ children }: { children: ReactNode }) => <span className="inq-h">{children}</span>
const list = (names: string[]) => names.join(', ').replace(/, ([^,]*)$/, ' et $1')
const times = (n: number, one: string, many = `${one}s`) => `${n} ${n > 1 ? many : one}`

/** What a tool gave on a term, in a few words. */
function gives({ tool, arguments: asked, result }: Call): string {
  if (!result) return 'réponse non enregistrée'
  const words = result.neighbours?.length ?? 0
  switch (tool) {
    case 'uses_by_work':
      return `${times(result.occurrences ?? 0, 'emploi')} dans ${times(result.passages ?? 0, 'passage')}`
    case 'sort_uses':
      return `${times(result.occurrences ?? 0, 'emploi')}, ${result.groups?.length ? `rangés en ${times(result.groups.length, 'groupe')}` : 'sans groupes'}`
    case 'cooccurrence':
      return result.pairs?.length ? times(result.pairs.length, 'rapprochement') : times(result.partners?.length ?? 0, 'mot associé', 'mots associés')
    default:
      return asked.mode === 'concept'
        ? `${times(result.found ?? 0, 'mot')} plus ${(result.found ?? 0) > 1 ? 'fréquents' : 'fréquent'} autour de lui qu’ailleurs`
        : `${times(words, 'mot')} ${words > 1 ? 'proches' : 'proche'} en français courant`
  }
}

/** Which tools were asked about the term, and for which question. */
export function Asked({ inquiry, term, calls, onOpen }: { inquiry: Inquiry; term: string; calls: Call[]; onOpen: OnOpen }) {
  return (
    <section className="inq-start">
      {calls.map((c, i) => (
        <div key={c.id}>
          <div>
            {calls[i - 1]?.question === c.question ? (
              <Head>Pour la même question</Head>
            ) : (
              <>
                <Head>L’agent se demande</Head>
                <Ask inquiry={inquiry} question={c.question} onOpen={onOpen} />
              </>
            )}
            {c.looking_for && <span className="inq-label">Il cherche : {fr(c.looking_for)}</span>}
          </div>
          <div>
            <Head>Il interroge</Head>
            <Tool name={c.tool} detail={toolDetail(c.tool, c.arguments.mode)} />
            {!!c.arguments.work_ids?.length && (
              <span className="inq-label">
                dans <em>{list(c.arguments.work_ids.map((w) => inquiry.works[w] ?? w))}</em>
              </span>
            )}
          </div>
          <div>
            <Head>{termsOf(c).length > 1 ? 'sur les mots' : 'sur le mot'}</Head>
            {termsOf(c).map((t, n) => (
              <span key={t}>
                {n > 0 && ', '}
                {key(t) === key(term) ? <strong className="inq-asked">{t}</strong> : <Term term={t} onOpen={onOpen} />}
              </span>
            ))}
          </div>
          <div>
            <Head>L’outil rend</Head>
            {gives(c)}
          </div>
        </div>
      ))}
    </section>
  )
}

/** From what a tool gave to what the agent kept: a row per later call, read as a sentence. */
export function TermFlow({ inquiry, flow, onOpen }: { inquiry: Inquiry; flow: Flow; onOpen: OnOpen }) {
  const cited = flow.rows.filter((r) => !r.aside)
  const rest = flow.rows.filter((r) => r.aside)
  const several = new Set(flow.asked.map((c) => c.tool)).size > 1
  // A section each: its headings stay in sight as long as its rows, no further
  const rows = (shown: FlowRow[], found: string) => (
    <section>
      <div className="inq-heads" aria-hidden="true">
        {['On retrouve', 'quand l’agent se demande', 'Il cherche ou lit', found, 'Il en retient'].map((h) => <Head key={h}>{h}</Head>)}
      </div>
      {shown.map((r) => <Row key={r.id} inquiry={inquiry} row={r} found={found} several={several} onOpen={onOpen} />)}
    </section>
  )
  return (
    <>
      {cited.length > 0 && rows(cited, flow.known ? 'Il cite' : 'Il trouve')}
      {rest.length > 0 && (
        <details className="inq-rest" open={!cited.length}>
          <summary>
            {cited.length
              ? `${rest.length > 1 ? `${rest.length} autres recherches ou lectures` : 'Une autre recherche ou lecture'}, dont aucun passage n’est cité dans la réponse`
              : 'Aucun passage trouvé ainsi n’est cité dans la réponse'}
          </summary>
          {rows(rest, 'Il trouve')}
        </details>
      )}
      <Legend recomputed={flow.recomputed} />
    </>
  )
}

/** One row is a small tree: its lines are drawn between the boxes, and a box under the pointer dims
 *  the branches it does not belong to. On a narrow screen the boxes are stacked, without the lines. */
function Row({ inquiry, row, found, several, onOpen }: {
  inquiry: Inquiry
  row: FlowRow
  found: string
  /** Several tools were asked: each word says which one gave it. */
  several: boolean
  onOpen: OnOpen
}) {
  const box = useRef<HTMLDivElement>(null)
  const boxes = useRef(new Map<string, HTMLElement>())
  const [paths, setPaths] = useState<string[]>([])
  const [over, setOver] = useState<string | null>(null)
  const lit = useMemo(() => (over ? connected(row, over) : null), [row, over])

  const draw = useCallback(() => {
    const from = box.current?.getBoundingClientRect()
    if (!from) return
    const next = row.edges.map((e) => {
      const [a, b] = [e.from, e.to].map((id) => boxes.current.get(id)?.getBoundingClientRect())
      if (!a || !b) return ''
      const y = (r: DOMRect) => r.top - from.top + Math.min(r.height / 2, HOOK)
      const [x1, x2] = [a.right - from.left, b.left - from.left]
      // Straight along its box, then a bend in the gap before the next column
      const bend = Math.max(x1, x2 - 36)
      const half = (bend + x2) / 2
      return `M${x1},${y(a)}H${bend}C${half},${y(a)} ${half},${y(b)} ${x2},${y(b)}`
    })
    setPaths((old) => (old.join() === next.join() ? old : next))
  }, [row])
  useLayoutEffect(() => {
    draw()
    if (typeof ResizeObserver === 'undefined') return
    const watch = new ResizeObserver(draw)
    if (box.current) watch.observe(box.current)
    boxes.current.forEach((el) => watch.observe(el))
    return () => watch.disconnect()
  }, [draw])

  const node = (n: FlowNode, children: ReactNode) => (
    <div
      key={n.id}
      data-node={n.id}
      className={`inq-n is-${n.content.type} ${n.content.type === 'word' && n.content.own ? 'is-own' : ''} ${lit?.nodes.has(n.id) ? 'is-on' : ''}`}
      ref={(el) => {
        if (el) boxes.current.set(n.id, el)
        else boxes.current.delete(n.id)
      }}
      onMouseEnter={() => setOver(n.id)}
      onMouseLeave={() => setOver(null)}
      onFocus={() => setOver(n.id)}
      onBlur={() => setOver(null)}
    >
      {children}
    </div>
  )

  const words = nodesOf(row, 'word')
  const from = ({ own, from: tools }: { own?: boolean; from: string[] }) =>
    several && !own && tools.length ? ` (${list(tools.map(toolName))})` : ''
  const wordGroup = (label: string, some: typeof words) => {
    // One label per origin, so that a word never seems to come from two tools at once
    const origins = [...new Set(some.map((w) => from(w.content)))]
    return origins.map((origin) => (
      <div className="inq-words" key={label + origin}>
        <span className="inq-label">{label + origin}</span>
        {some.filter((w) => from(w.content) === origin).map((w) => node(w, (
          <>
            {w.content.word}
            {w.content.said && key(w.content.said) !== key(w.content.word) && <small>dit «&nbsp;{w.content.said}&nbsp;»</small>}
          </>
        )))}
      </div>
    ))
  }
  const returned = words.filter((w) => !w.content.own && w.content.kind !== 'declared')
  const declared = words.filter((w) => w.content.kind === 'declared')
  const leads = nodesOf(row, 'lead')
  const results = nodesOf(row, 'result')
  const [question] = nodesOf(row, 'question')
  const call = nodesOf(row, 'call')[0]
  const targets = (id: string) => row.edges.filter((e) => e.from === id).map((e) => e.to)
  // Passages that lead to the same notes share a line of the row
  const groups: { ids: string; passages: ReturnType<typeof passagesOf> }[] = []
  for (const p of passagesOf(row)) {
    const ids = targets(p.id).join('|')
    const last = groups.at(-1)
    if (last?.ids === ids) last.passages.push(p)
    else groups.push({ ids, passages: [p] })
  }
  const onlyDeclared = [...words, ...leads, ...results].every((n) => n.content.kind === 'declared')

  return (
    <div className={`inq-flow ${lit ? 'is-focused' : ''}`} ref={box}>
      <svg aria-hidden="true">
        {row.edges.map((e, i) => <path key={`${e.from}>${e.to}`} d={paths[i]} className={`is-${e.kind} ${lit?.edges.has(i) ? 'is-on' : ''}`} />)}
      </svg>
      <div className={`inq-cell ${onlyDeclared ? 'is-declared' : 'is-noted'}`}>
        <Head>On retrouve</Head>
        {wordGroup('le mot demandé', words.filter((w) => w.content.own))}
        {wordGroup(returned.length > 1 ? 'des mots rendus' : 'un mot rendu', returned)}
        {wordGroup('repris, selon l’agent', declared)}
        {leads.map((l) => (
          <div className="inq-words" key={l.id}>
            <span className="inq-label">
              un passage signalé par {list(l.content.from.map(toolName))}
              {(l.content.occurrences ?? 0) > 1 && `, ${l.content.occurrences} emplois du mot`}
            </span>
            {node(l, l.content.extract ? `… ${fr(l.content.extract)} …` : 'Extrait non enregistré')}
          </div>
        ))}
        {results.map((r) => (
          <div className="inq-words" key={r.id}>
            <span className="inq-label">un résultat de {list(r.content.from.map(toolName))}, selon l’agent</span>
            {node(r, <ResultText point={r.content.point} works={inquiry.works} />)}
          </div>
        ))}
      </div>
      <div className="inq-cell">
        <Head>quand l’agent se demande</Head>
        {node(question, <Ask inquiry={inquiry} question={question.content.id} onOpen={onOpen} />)}
      </div>
      {!call ? (
        <p className="inq-cell inq-small is-last">L’agent dit que cette question part de ce résultat.</p>
      ) : (
        <>
          <div className="inq-cell">
            <Head>{call.content.tool === 'read_span' ? 'Il lit' : call.content.terms ? 'Il interroge' : 'Il cherche'}</Head>
            {node(call, <Does inquiry={inquiry} content={call.content} lead={leads.length > 0} onOpen={onOpen} />)}
          </div>
          <div className="inq-outs">
            {call.content.terms && (
              <p className="inq-cell inq-small is-last">
                Cet outil rend des mots ou des comptes, pas un passage à citer. La suite est dans la fenêtre{' '}
                {call.content.terms.length > 1 ? 'de ces mots' : 'de ce mot'}.
              </p>
            )}
            {!call.content.terms && !groups.length && (
              <p className="inq-cell inq-small is-last">{call.content.failed ? 'La recherche a échoué.' : 'Aucun passage rendu.'}</p>
            )}
            {groups.map((g) => (
              <div className="inq-out" key={g.passages[0].id}>
                <div className="inq-cell">
                  <Head>{found}</Head>
                  {g.passages.map((p) => node(p, (
                    <button
                      type="button"
                      title={refText(inquiry.passages, p.content.id, true)}
                      onClick={() => onOpen({ kind: 'passage', id: p.content.id })}
                    >
                      <Reference passages={inquiry.passages} passage={p.content.id} />
                      {p.content.rank && <small>rang {p.content.rank} sur {call.content.returned}</small>}
                    </button>
                  )))}
                </div>
                <div className="inq-cell">
                  <Head>Il en retient</Head>
                  {nodesOf(row, 'finding').filter((f) => g.ids.split('|').includes(f.id)).map((f) => node(f, (
                    <Finding inquiry={inquiry} content={f.content} onOpen={onOpen} />
                  )))}
                  {!g.ids && <p className="inq-small">Rien de noté.</p>}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
const passagesOf = (row: FlowRow) => nodesOf(row, 'passage')

function Ask({ inquiry, question, onOpen }: { inquiry: Inquiry; question: string; onOpen: OnOpen }) {
  return (
    <button type="button" className="inq-bubble inq-ask" title="Voir dans l’arbre" onClick={() => onOpen({ kind: 'questions', ids: [question] })}>
      {fr(index(inquiry).questions.get(question)?.text ?? question)}
    </button>
  )
}

type CallContent = Extract<FlowNode['content'], { type: 'call' }>
function Does({ inquiry, content, lead, onOpen }: { inquiry: Inquiry; content: CallContent; lead: boolean; onOpen: OnOpen }) {
  const { tool, detail, query, said, terms, returned } = content
  return (
    <>
      <Tool name={tool} detail={detail} />
      {terms && <div>sur {terms.map((t, i) => <span key={t}>{i > 0 && ', '}<Term term={t} onOpen={onOpen} /></span>)}</div>}
      {query && <div>{bold(fr(query), said)}</div>}
      {query && key(query) === key(inquiry.trace.question) && <small>C’est la question de départ, mot pour mot.</small>}
      {tool === 'read_span' && <div>{lead ? 'le passage signalé' : 'un passage'}</div>}
      {returned !== undefined && !content.failed && <small>{times(returned, 'passage rendu', 'passages rendus')}</small>}
    </>
  )
}

type FindingContent = Extract<FlowNode['content'], { type: 'finding' }>
function Finding({ inquiry, content, onOpen }: { inquiry: Inquiry; content: FindingContent; onOpen: OnOpen }) {
  const [unfolded, setUnfolded] = useState(false)
  // Not after « p. » : an abbreviation ends no sentence
  const first = content.note.split(/(?<=\S{3}\.|;) /)[0].replace(/ ?;$/, '.')
  return (
    <div className="inq-bubble">
      <span className="inq-label">{content.label}</span>
      <Noted passages={inquiry.passages} text={unfolded ? content.note : first} on={content.on} onOpen={onOpen} />{' '}
      {first.length < content.note.length && (
        <button type="button" className="inq-link" aria-expanded={unfolded} onClick={() => setUnfolded(!unfolded)}>
          {unfolded ? 'Réduire' : 'Lire la suite'}
        </button>
      )}
    </div>
  )
}

/** The words said again, in bold where the query says them. */
function bold(text: string, said: string[]) {
  if (!said.length) return text
  const escaped = [...said]
    .sort((a, b) => b.length - a.length)
    .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/['’]/g, "['’]"))
  const pattern = new RegExp(`(?<![\\p{L}\\p{N}_-])(${escaped.join('|')})(?![\\p{L}\\p{N}_-])`, 'giu')
  const words = new Set(said.map(key))
  return text.split(pattern).map((piece, i) => (words.has(key(piece)) ? <strong key={i}>{piece}</strong> : piece))
}
