import type { ReactNode } from 'react'
import { cutAtTerms } from './markup'
import { LEXICAL_TOOLS, fr, index, termsBehind, termsOf } from './model'
import { toolName } from './tools'
import { cutAtPassages, refText, reference, type References } from './references'
import type { Call, Inquiry, OnOpen } from './types'

export function Tool({ name, detail }: { name: string; detail?: string }) {
  return (
    <span className="inq-tool" title={name}>
      {toolName(name)}
      {detail && <small>{detail}</small>}
    </span>
  )
}

/** A passage named in the form due to the reader; `long` adds the text of a collection it comes from. */
export function Reference({ passages, passage, long }: { passages: References; passage: string; long?: boolean }) {
  const ref = reference(passages, passage)
  if (!ref) return passage
  return (
    <>
      {long && fr(ref.text)}
      <em>{ref.work}</em>, {ref.place}
    </>
  )
}

/** A text of the agent, the passages it names in the same form, and open to a click when there is `onOpen`. */
export function Noted({ passages, text, on, onOpen, rest }: {
  passages: References
  text: string
  /** Passages given beside the text as its support. */
  on?: string[]
  onOpen?: OnOpen
  /** Draws what lies between the references. */
  rest?: (text: string) => ReactNode
}) {
  return cutAtPassages(passages, fr(text), on).map((p, i) => (
    <span key={i}>{p.passage ? <Cite passages={passages} passage={p.passage} onOpen={onOpen} /> : rest ? rest(p.said) : p.said}</span>
  ))
}

/** A text whose terms open their window, and whose passages open their path. */
export function Said({ inquiry, text, on, onOpen }: { inquiry: Inquiry; text: string; on?: string[]; onOpen: OnOpen }) {
  const rest = (piece: string) =>
    cutAtTerms(inquiry, piece).map((p, i) =>
      p.term ? (
        <Term key={i} term={p.term} onOpen={onOpen}>
          {p.said}
        </Term>
      ) : (
        p.said
      ),
    )
  return <Noted passages={inquiry.passages} text={text} on={on} onOpen={onOpen} rest={rest} />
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

/** What a call asks, after the name of its tool. */
export function CallSaid({ inquiry, call, onOpen }: { inquiry: Inquiry; call: Call; onOpen: OnOpen }) {
  const { calls } = index(inquiry)
  const signalled = inquiry.computed.leads_opened[call.id] ?? []
  return (
    <>
      {call.tool === 'search' && fr(`« ${call.arguments.query} »`)}
      {LEXICAL_TOOLS.includes(call.tool) && (
        <>
          sur <Terms terms={termsOf(call)} onOpen={onOpen} />
        </>
      )}
      {call.tool === 'read_span' &&
        (signalled.length > 0 ? (
          <>
            ouvre un passage signalé par {[...new Set(signalled.map((id) => `« ${toolName(calls.get(id)!.tool)} »`))].join(' et ')} sur{' '}
            <Terms terms={termsBehind(inquiry, signalled)} onOpen={onOpen} />
          </>
        ) : call.arguments.start_word ? (
          'lit la suite d’un passage long'
        ) : (
          'ouvre un passage'
        ))}
      {call.failed && ' (échec)'}
    </>
  )
}

/** A button within a text. A real one would not break at the end of a line. */
export function Press({ className, title, pressed, onPress, children }: {
  className: string
  title?: string
  pressed?: boolean
  onPress: () => void
  children: ReactNode
}) {
  return (
    <span
      role="button"
      tabIndex={0}
      className={className}
      title={title}
      aria-pressed={pressed}
      onClick={onPress}
      onKeyDown={(e) => {
        if (e.key !== 'Enter' && e.key !== ' ') return
        e.preventDefault()
        onPress()
      }}
    >
      {children}
    </span>
  )
}

/** Without `onOpen`, a reference that is only read. */
export function Cite({ passages, passage, onOpen, pressed }: {
  passages: References
  passage: string
  onOpen?: OnOpen
  pressed?: boolean
}) {
  const ref = <Reference passages={passages} passage={passage} />
  if (!onOpen) return <span className="inq-cite">{ref}</span>
  return (
    <Press
      className="inq-cite is-open"
      title={refText(passages, passage, true)}
      pressed={pressed}
      onPress={() => onOpen({ kind: 'passage', id: passage })}
    >
      {ref}
    </Press>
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
