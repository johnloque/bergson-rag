import { useEffect, useRef, useState } from 'react'
import { Cite, Noted, Said, Terms, Tool } from './bits'
import { NoStart, StartsFrom } from './Start'
import {
  LEXICAL_TOOLS, asideNotes, branch, doorsOf, fr, index, noteOf, statusOf, termsBehind, termsOf, termsSaid, wordsTaken, workOf, type Note,
} from './model'
import { toolName } from './tools'
import type { Call, Inquiry, OnOpen, Question } from './types'
import './inquiry.css'

export interface QuestionTreeProps {
  inquiry: Inquiry
  onOpen: OnOpen
  /** Questions to bring out, and why; the others fade. */
  highlight?: { ids: string[]; reason: string } | null
  /** Changes when the tree must come into view; a single question is unfolded. */
  reveal?: string | null
  onClear?: () => void
}

export function QuestionTree({ inquiry, onOpen, highlight, reveal, onClear }: QuestionTreeProps) {
  const [open, setOpen] = useState<Set<string>>(new Set())
  const root = useRef<HTMLDivElement>(null)
  const ids = highlight?.ids ?? []
  const only = ids.length === 1 ? ids[0] : null

  const [revealed, setRevealed] = useState<string | null>(null)
  if (reveal && reveal !== revealed) {
    setRevealed(reveal)
    if (only) setOpen(new Set(open).add(only))
  }
  useEffect(() => {
    if (!reveal || !root.current) return
    const at = only ? root.current.querySelector(`[data-question="${only}"]`) : root.current
    at?.scrollIntoView?.({ block: only ? 'center' : 'start' })
  }, [reveal, only])

  const toggle = (id: string) =>
    setOpen((o) => {
      const next = new Set(o)
      if (!next.delete(id)) next.add(id)
      return next
    })
  const above = new Set(ids.flatMap((id) => branch(inquiry, id).map((q) => q.id)))
  const start = inquiry.trace.questions.find((q) => !q.parent)
  const older = inquiry.trace.format === undefined

  const node = (q: Question): React.ReactNode => {
    const children = inquiry.trace.questions.filter((c) => c.parent === q.id)
    const status = statusOf(inquiry, q)
    const start = inquiry.computed.starts[q.id]
    const work = workOf(inquiry, q)
    const on = ids.includes(q.id) || (only !== null && above.has(q.id))
    return (
      <li key={q.id}>
        <div className={`inq-node ${on ? 'is-on' : above.has(q.id) ? 'is-above' : ''}`} data-question={q.id}>
          <button type="button" className="inq-head" aria-expanded={open.has(q.id)} onClick={() => toggle(q.id)}>
            <span className="inq-sign" aria-hidden="true">
              {open.has(q.id) ? '−' : '+'}
            </span>
            <span className="inq-title">
              {fr(q.parent ? q.text : `Question de départ : ${q.text}`)}
              {work && <small className="inq-work"> <em>{work.title}</em>{work.year && `, ${work.year}`}</small>}
            </span>
            {q.kind === 'counter_check' && <span className="inq-mark">contre-épreuve</span>}
            {status && <span className={`inq-status is-${inquiry.computed.verdicts[q.id]?.verdict ?? 'none'}`}>{status.text}</span>}
          </button>
          {start ? (
            <StartsFrom
              start={start} passages={inquiry.passages} works={inquiry.works} onOpen={onOpen} results
              asked={(id) => index(inquiry).questions.get(id)?.text}
            />
          ) : (
            q.parent && <NoStart />
          )}
          {open.has(q.id) && <Body inquiry={inquiry} question={q} onOpen={onOpen} />}
        </div>
        {children.length > 0 && <ul className="inq-kids">{children.map(node)}</ul>}
      </li>
    )
  }

  return (
    <div className={`inq inq-tree ${ids.length ? 'is-focused' : ''}`} ref={root}>
      {older && (
        <p className="inq-small">
          Trace d’un format ancien : verdicts, page finale et réponses des outils lexicaux n’y sont pas enregistrés.
        </p>
      )}
      {highlight && ids.length > 0 && (
        <p className="inq-small" role="status">
          {highlight.reason}.{' '}
          {onClear && (
            <button type="button" className="inq-link" onClick={onClear}>
              Tout réafficher
            </button>
          )}
        </p>
      )}
      {start && <ul className="inq-kids">{node(start)}</ul>}
    </div>
  )
}

function Body({ inquiry, question, onOpen }: { inquiry: Inquiry; question: Question; onOpen: OnOpen }) {
  const { trace, computed } = inquiry
  const { moves } = index(inquiry)
  const about = trace.moves.filter((m) => m.question === question.id)
  const answer = moves.get(computed.answers[question.id] ?? '')
  const replaced = about.filter((m) => m.kind === 'answers' && m !== answer)
  const judged = moves.get(computed.verdicts[question.id]?.move ?? '')
  const verdictNote = judged?.verdicts?.filter((v) => v.question === question.id).at(-1)?.note
  const reports = about.filter((m) => ['astonishment', 'tension', 'links'].includes(m.kind))
  const reshaped = trace.moves.filter((m) => m.kind === 'reshapes' && m.questions?.includes(question.id))
  const calls = trace.calls.filter((c) => c.question === question.id)
  const hypothesis = question.hypothesis ?? question.expects
  const block = (title: string, notes: Note[]) =>
    notes.length > 0 && (
      <>
        <h4>{title}</h4>
        {notes.map((n, i) => (
          <p key={i}>
            <Said inquiry={inquiry} text={n.note} on={n.on} onOpen={onOpen} />
          </p>
        ))}
      </>
    )
  return (
    <div className="inq-body">
      {answer && block('Réponse', [noteOf(answer)])}
      {block('Hypothèse', hypothesis ? [{ note: hypothesis, on: [] }] : [])}
      {block('Compte rendu des lectures', [
        ...(judged && verdictNote ? [{ ...noteOf(judged), note: verdictNote }] : []),
        ...reports.map(noteOf),
      ])}
      {block('Question remaniée', reshaped.map(noteOf))}
      {replaced.length > 0 && (
        <details>
          <summary className="inq-small">Réponses remplacées depuis</summary>
          {replaced.map((m) => (
            <p key={m.id}>
              <Noted passages={inquiry.passages} text={m.note} on={noteOf(m).on} onOpen={onOpen} />
            </p>
          ))}
        </details>
      )}
      <h4>Recherches</h4>
      {calls.length === 0 && <p>Aucune en propre.</p>}
      {calls.map((c) => (
        <CallLine key={c.id} inquiry={inquiry} call={c} onOpen={onOpen} />
      ))}
    </div>
  )
}

function CallLine({ inquiry, call, onOpen }: { inquiry: Inquiry; call: Call; onOpen: OnOpen }) {
  const { cited, calls } = index(inquiry)
  const words = wordsTaken(inquiry, call)
  const signalled = inquiry.computed.leads_opened[call.id] ?? []
  const near = inquiry.computed.near_copies[call.id]
  const returned = call.returned ?? []
  const shown = returned.filter((p) => cited.has(p))
  const others = returned.filter((p) => !cited.has(p))
  return (
    <div className="inq-call">
      <div>
        <Tool name={call.tool} />{' '}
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
      </div>
      {call.looking_for && <p className="inq-small">Cherché : {call.looking_for}</p>}
      {words.map((w) => (
        <p className="inq-small" key={w.call + w.word}>
          {w.source === 'declared' ? 'Mot repris, selon l’agent : ' : 'Mot rendu puis repris : '}«&nbsp;{w.word}&nbsp;»
          {w.as && ` (« ${w.as} »)`}, rendu autour de <Terms terms={termsBehind(inquiry, [w.call])} onOpen={onOpen} />
        </p>
      ))}
      {near && (
        <p className="inq-small">
          Reprend presque les mots d’un passage que l’agent n’avait pas encore lu :{' '}
          <Cite passages={inquiry.passages} passage={near} onOpen={onOpen} />
        </p>
      )}
      {termsSaid(inquiry, call).map((t) => (
        <p className="inq-small" key={t.term}>
          Terme étudié plus tôt, redit ici : <Terms terms={[t.term]} onOpen={onOpen} />
          {t.as && ` (« ${t.as} »)`}
        </p>
      ))}
      {!LEXICAL_TOOLS.includes(call.tool) && (
        <div className="inq-refs">
          {shown.map((p) => (
            <Cite key={p} passages={inquiry.passages} passage={p} onOpen={onOpen} />
          ))}
          {inquiry.trace.answer && returned.length > 0 && shown.length === 0 && <span className="inq-small">aucun passage cité</span>}
          {others.length > 0 && (
            <details>
              <summary className="inq-small">
                {others.length} {shown.length ? 'autre' : 'passage'}
                {others.length > 1 && 's'}
              </summary>
              {others.map((p) => (
                <Other key={p} inquiry={inquiry} passage={p} onOpen={onOpen} />
              ))}
            </details>
          )}
        </div>
      )}
    </div>
  )
}

function Other({ inquiry, passage, onOpen }: { inquiry: Inquiry; passage: string; onOpen: OnOpen }) {
  const notes = asideNotes(inquiry, passage)
  return (
    <div className="inq-small">
      <Cite passages={inquiry.passages} passage={passage} onOpen={onOpen} />
      {notes.length > 0 && ' écarté : '}
      {notes.map((n, i) => (
        <span key={i}>
          <Noted passages={inquiry.passages} text={n.note} on={n.on} onOpen={onOpen} />{' '}
        </span>
      ))}
      {doorsOf(inquiry, passage).length > 1 && notes.length === 0 && ' trouvé plusieurs fois'}
    </div>
  )
}
