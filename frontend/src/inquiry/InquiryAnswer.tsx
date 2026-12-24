import Markdown, { defaultUrlTransform } from 'react-markdown'
import { linked, readLink } from './markup'
import { Cite, Term } from './bits'
import { fr, index } from './model'
import type { Inquiry, OnOpen, Target } from './types'
import './inquiry.css'

interface PageTextProps {
  inquiry: Inquiry
  part: number
  text: string
  onOpen: OnOpen
  selected?: Target | null
  terms?: boolean
}

/** A piece of the final page, its quotes, references and terms turned into buttons. */
export function PageText({ inquiry, part, text, onOpen, selected, terms = true }: PageTextProps) {
  const isOpen = (kind: Target['kind'], value: string) =>
    selected?.kind === kind && (selected.kind === 'term' ? selected.term : selected.kind === 'passage' && selected.id) === value
  return (
    <Markdown
      urlTransform={(url) => (readLink(url) ? url : defaultUrlTransform(url))}
      components={{
        a({ href, children }) {
          const link = readLink(href)
          if (!link) return <a href={href}>{children}</a>
          if (link.kind === 'term')
            return (
              <Term term={link.value} onOpen={onOpen} pressed={isOpen('term', link.value)}>
                {children}
              </Term>
            )
          if (link.kind === 'cite')
            return <Cite inquiry={inquiry} passage={link.value} onOpen={onOpen} pressed={isOpen('passage', link.value)} />
          const open = () => onOpen({ kind: 'passage', id: link.value })
          return (
            <span
              role="button"
              tabIndex={0}
              className="inq-quote"
              aria-pressed={isOpen('passage', link.value)}
              onClick={open}
              onKeyDown={(e) => {
                if (e.key !== 'Enter' && e.key !== ' ') return
                e.preventDefault()
                open()
              }}
            >
              {children}
            </span>
          )
        },
      }}
    >
      {linked(inquiry, part, text, terms)}
    </Markdown>
  )
}

export interface InquiryAnswerProps {
  inquiry: Inquiry
  onOpen: OnOpen
  /** What the host shows at the moment, marked in the text. */
  selected?: Target | null
}

/** The final page of the inquiry; without one, the last answer noted on the user's question. */
export function InquiryAnswer({ inquiry, onOpen, selected }: InquiryAnswerProps) {
  const { trace, computed } = inquiry
  if (trace.answer)
    return (
      <div className="inq inq-answer">
        {trace.answer.parts.map((p, i) => (
          <PageText key={i} inquiry={inquiry} part={i} text={p.text} onOpen={onOpen} selected={selected} />
        ))}
      </div>
    )
  const noted = index(inquiry).moves.get(computed.answers.q0 ?? '')
  return (
    <div className="inq">
      <p className="inq-small">
        {trace.stop
          ? 'La page finale n’est pas enregistrée dans cette trace.'
          : 'Cette enquête n’a pas été menée à son terme.'}
        {noted && ' Voici la dernière réponse que l’agent a notée pour la question de départ.'}
      </p>
      {noted && (
        <div className="inq-answer">
          <p>{fr(noted.note)}</p>
        </div>
      )}
    </div>
  )
}
