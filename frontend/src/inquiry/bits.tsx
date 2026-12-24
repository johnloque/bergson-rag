import { cutAtTerms } from './markup'
import { fr, longRef, shortRef, toolName } from './model'
import type { Inquiry, OnOpen } from './types'

export function Tool({ name, detail }: { name: string; detail?: string }) {
  return (
    <span className="inq-tool" title={name}>
      {toolName(name)}
      {detail && <small>{detail}</small>}
    </span>
  )
}

/** A text whose terms open their window. */
export function Said({ inquiry, text, onOpen }: { inquiry: Inquiry; text: string; onOpen: OnOpen }) {
  return cutAtTerms(inquiry, fr(text)).map((p, i) =>
    p.term ? (
      <Term key={i} term={p.term} onOpen={onOpen}>
        {p.said}
      </Term>
    ) : (
      p.said
    ),
  )
}

export function Term({ term, onOpen, pressed, children }: {
  term: string
  onOpen: OnOpen
  pressed?: boolean
  children?: React.ReactNode
}) {
  return (
    <button type="button" className="inq-term" aria-pressed={pressed} onClick={() => onOpen({ kind: 'term', term })}>
      {children ?? term}
    </button>
  )
}

export function Terms({ terms, onOpen }: { terms: string[]; onOpen: OnOpen }) {
  return terms.map((term, i) => (
    <span key={term}>
      {i > 0 && (i === terms.length - 1 ? ' et ' : ', ')}
      <Term term={term} onOpen={onOpen} />
    </span>
  ))
}

export function Cite({ inquiry, passage, onOpen, pressed }: {
  inquiry: Inquiry
  passage: string
  onOpen: OnOpen
  pressed?: boolean
}) {
  return (
    <button
      type="button"
      className="inq-cite"
      title={longRef(inquiry, passage)}
      aria-pressed={pressed}
      onClick={() => onOpen({ kind: 'passage', id: passage })}
    >
      {shortRef(inquiry, passage)}
    </button>
  )
}

/** What the lines mean: what a tool recorded, what the agent declared, what was only noticed. */
export function Legend({ recomputed }: { recomputed?: boolean }) {
  return (
    <div className="inq-key">
      <span>
        <i />
        enregistré
      </span>
      <span>
        <i className="is-declared" />
        lien déclaré par l’agent
      </span>
      <span>
        <i className="is-noted" />
        repris ensuite : constaté, sans dire que l’un a causé l’autre
        {recomputed && ' (calculé à l’affichage, cette trace ne le notait pas)'}
      </span>
    </div>
  )
}
