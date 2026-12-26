import { useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Noted, Reference, Term, Tool } from './bits'
import { GAP, LEFT, TOTAL, WIDTHS, layout, type Layout } from './layout'
import { asideNotes, connected, flowOf, fr, index, key, type FlowNode } from './model'
import { refText } from './references'
import type { Inquiry, OnOpen } from './types'

const HEADS = ['', '', 'Mot repris', 'Pour répondre à', 'Requête', '', 'Passage', 'Ce que l’agent en retient']
const EMPTY: Layout = { top: {}, bandTop: null, height: 0, middle: {} }

/** From the question under which a tool was called to what the agent kept of the passages. */
export function TermFlow({ inquiry, term, onOpen }: { inquiry: Inquiry; term: string; onOpen: OnOpen }) {
  const flow = useMemo(() => flowOf(inquiry, term), [inquiry, term])
  const boxes = useRef(new Map<string, HTMLDivElement>())
  const band = useRef<HTMLDivElement>(null)
  const [unfolded, setUnfolded] = useState<Set<string>>(new Set())
  const [place, setPlace] = useState<Layout>(EMPTY)
  const [over, setOver] = useState<string | null>(null)
  const lit = useMemo(() => (over ? connected(flow, over) : null), [flow, over])

  useLayoutEffect(() => {
    const height = (id: string) => boxes.current.get(id)?.offsetHeight ?? 0
    setPlace(layout(flow, height, band.current?.offsetHeight ?? 0))
  }, [flow, unfolded])

  const wide = (n: FlowNode) => n.content.type === 'lead'
  const width = (n: FlowNode) => (wide(n) ? WIDTHS[2] + GAP + WIDTHS[3] : WIDTHS[n.col])
  const anyLead = flow.nodes.some(wide)
  const anyWord = flow.nodes.some((n) => n.content.type === 'word')
  const heads = [...HEADS]
  if (anyLead && !anyWord) heads.splice(2, 3, 'Passage signalé', '', '')
  const spot = new Map(flow.nodes.map((n) => [
    n.id,
    { left: LEFT[n.col], right: LEFT[n.col] + width(n), y: place.middle[n.id] ?? 0 },
  ]))
  const fold = (id: string) =>
    setUnfolded((u) => {
      const next = new Set(u)
      if (!next.delete(id)) next.add(id)
      return next
    })

  return (
    <div className="inq-scroll">
      <div className={`inq-lane ${lit ? 'is-focused' : ''}`} style={{ width: TOTAL, height: place.height }}>
        <svg width={TOTAL} height={place.height} aria-hidden="true">
          {flow.edges.map((e, i) => {
            const a = spot.get(e.from)!
            const b = spot.get(e.to)!
            const half = (a.right + b.left) / 2
            return (
              <path
                key={i}
                className={`is-${e.kind} ${lit?.edges.has(i) ? 'is-on' : ''}`}
                d={`M${a.right},${a.y}C${half},${a.y} ${half},${b.y} ${b.left},${b.y}`}
              />
            )
          })}
        </svg>
        {heads.map((h, i) => h && (
          <div className="inq-col" key={i} style={{ left: LEFT[i], whiteSpace: 'nowrap' }}>
            {h}
          </div>
        ))}
        {flow.nodes.some((n) => n.aside) && (
          <div className="inq-band" ref={band} style={{ top: place.bandTop ?? 0 }}>
            <strong>Requêtes et lectures dont aucun passage n’est cité dans la réponse</strong>
            <div className="inq-small">Ce que l’agent en a gardé comme appui, et ce qu’il a écarté.</div>
          </div>
        )}
        {flow.nodes.map((n) => (
          <div
            key={n.id}
            data-node={n.id}
            className={`inq-n ${n.aside ? 'is-aside' : ''} ${lit?.nodes.has(n.id) ? 'is-on' : ''}`}
            style={{ left: LEFT[n.col], width: width(n), top: place.top[n.id] ?? 0 }}
            ref={(el) => {
              if (el) boxes.current.set(n.id, el)
              else boxes.current.delete(n.id)
            }}
            onMouseEnter={() => setOver(n.id)}
            onMouseLeave={() => setOver(null)}
            onFocus={() => setOver(n.id)}
            onBlur={() => setOver(null)}
          >
            <Content inquiry={inquiry} node={n} onOpen={onOpen} unfolded={unfolded.has(n.id)} onFold={() => fold(n.id)} />
          </div>
        ))}
      </div>
    </div>
  )
}

function Content({ inquiry, node, onOpen, unfolded, onFold }: {
  inquiry: Inquiry
  node: FlowNode
  onOpen: OnOpen
  unfolded: boolean
  onFold: () => void
}) {
  const { content } = node
  switch (content.type) {
    case 'question':
      return (
        <div className="inq-bubble">
          {node.col === 4 && <span className="inq-label">Pour répondre à</span>}
          <button
            type="button"
            className="inq-ask"
            title="Voir dans l’arbre"
            onClick={() => onOpen({ kind: 'questions', ids: [content.id] })}
          >
            {fr(index(inquiry).questions.get(content.id)?.text ?? content.id)}
          </button>
          {content.aim && <span className="inq-label">Cherché : {content.aim}</span>}
        </div>
      )
    case 'tool':
      return <Tool name={content.name} detail={content.detail} />
    case 'word':
      return (
        <div className={`inq-box ${content.own ? 'is-own' : ''}`}>
          {content.word}
          {content.own && <span className="inq-label">le terme lui-même</span>}
          {content.said && <span className="inq-label">redit «&nbsp;{content.said}&nbsp;»</span>}
        </div>
      )
    case 'lead':
      return (
        <div className="inq-box is-text">
          <span className="inq-label">
            Passage signalé
            {content.occurrences !== undefined && content.occurrences > 1 && `, ${content.occurrences} occurrences`}
          </span>
          {content.extract ? <span className="inq-extract">… {fr(content.extract)} …</span> : 'Extrait non enregistré'}
        </div>
      )
    case 'query':
      return (
        <div className="inq-box">
          {content.terms
            ? content.terms.map((t) => (
                <div key={t}>
                  <Term term={t} onOpen={onOpen} />
                </div>
              ))
            : bold(fr(content.text), content.said)}
          {key(content.text) === key(inquiry.trace.question) && (
            <span className="inq-label">C’est la question de départ, mot pour mot.</span>
          )}
        </div>
      )
    case 'passage':
      return (
        <button
          type="button"
          className="inq-box is-text"
          title={refText(inquiry.passages, content.id, true)}
          onClick={() => onOpen({ kind: 'passage', id: content.id })}
        >
          <Reference passages={inquiry.passages} passage={content.id} />
        </button>
      )
    case 'passages':
      return (
        <div className="inq-box is-text">
          <span className="inq-label">{content.used ? 'En appui' : asideNotes(inquiry, content.ids[0]).length ? 'À l’écart' : 'Sans suite notée'}</span>
          {content.ids.map((id) => (
            <button
              type="button"
              className="inq-ask"
              key={id}
              onClick={() => onOpen({ kind: 'passage', id })}
            >
              <Reference passages={inquiry.passages} passage={id} />
            </button>
          ))}
        </div>
      )
    case 'finding': {
      const first = content.note.split(/(?<=[.;]) /)[0].replace(/ ?;$/, '.')
      const more = first.length < content.note.length
      return (
        <div className="inq-bubble">
          <span className="inq-label">{content.label}</span>
          <Noted passages={inquiry.passages} text={unfolded ? content.note : first} on={content.on} onOpen={onOpen} />{' '}
          {more && (
            <button type="button" className="inq-link" aria-expanded={unfolded} onClick={onFold}>
              {unfolded ? 'Réduire' : 'Lire la suite'}
            </button>
          )}
        </div>
      )
    }
  }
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
