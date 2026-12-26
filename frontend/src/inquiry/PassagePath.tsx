import { useLayoutEffect, useRef } from 'react'
import { PageText } from './InquiryAnswer'
import { Legend, Noted, Reference, Said, Terms, Tool } from './bits'
import { branch, fr, index, pathOf, sentencesCiting, startsFrom, termsBehind, termsSaid, wordsTaken } from './model'
import type { Call, Inquiry, OnOpen, PassageText } from './types'
import './inquiry.css'

export interface PassagePathProps {
  inquiry: Inquiry
  passage: string
  onOpen: OnOpen
  /** The text of the passage, when the host has it. */
  text?: PassageText | null
  textError?: string | null
  /** Called when the reader unfolds the passage: the host fetches its text. */
  onRead?: (passage: string) => void
}

/** Why a passage is there: from the user's question to the place of the answer that cites it. */
export function PassagePath({ inquiry, passage, onOpen, text, textError, onRead }: PassagePathProps) {
  const path = pathOf(inquiry, passage)
  const { door } = path
  const questions = door ? branch(inquiry, door.question) : []
  const sentences = sentencesCiting(inquiry, passage)
  const supported = path.parts.some((p) => p.supported)
  return (
    <div className="inq">
      {door && (
        <p>
          <button type="button" className="inq-link" onClick={() => onOpen({ kind: 'questions', ids: [door.question] })}>
            Voir la question dans l’arbre
          </button>
        </p>
      )}
      {questions.map((q, i) => (
        <div key={q.id}>
          {i > 0 && (
            <div className="inq-by">
              <span className="inq-agent">
                {inquiry.computed.starts[q.id]?.points.length ? startsFrom(inquiry.computed.starts[q.id].points[0].kind) : q.kind === 'counter_check' ? 'contre-épreuve' : 'sous-question'}
              </span>
            </div>
          )}
          <div className="inq-step">
            <span className="inq-label">{i ? 'Question' : 'Question de départ'}</span>
            <Said inquiry={inquiry} text={q.text} onOpen={onOpen} />
          </div>
        </div>
      ))}
      {door ? <Door inquiry={inquiry} call={door} passage={passage} onOpen={onOpen} /> : (
        <p className="inq-small">Un outil a signalé ce passage ; l’agent ne l’a pas ouvert.</p>
      )}
      <div className="inq-step is-passage">
        <span className="inq-label">Passage</span>
        <strong>
          <Reference passages={inquiry.passages} passage={passage} long />
        </strong>
        <details onToggle={(e) => e.currentTarget.open && onRead?.(passage)}>
          <summary className="inq-small">Lire le passage</summary>
          {text ? <MarkedText text={text} /> : <p className="inq-small">{textError ?? 'Chargement…'}</p>}
        </details>
      </div>
      {path.steps.map((s, i) => (
        <div key={s.id}>
          <div className="inq-by">{i === 0 && path.use && <span className="inq-agent">{fr(`« ${path.use.quote} »`)}</span>}</div>
          <div className="inq-step is-agent">
            <span className="inq-label">{s.label}</span>
            <Said inquiry={inquiry} text={s.note} on={s.on} onOpen={onOpen} />
          </div>
        </div>
      ))}
      {path.setAside.length > 0 && !path.steps.length && (
        <>
          <div className="inq-by" />
          <div className="inq-step is-agent">
            <span className="inq-label">Mis à l’écart</span>
            {path.setAside.map((n, i) => (
              <span key={i}>
                <Noted passages={inquiry.passages} text={n.note} on={n.on} onOpen={onOpen} />{' '}
              </span>
            ))}
          </div>
        </>
      )}
      {!path.steps.length && !path.setAside.length && (
        <div className="inq-by is-missing">La trace ne dit pas ce que l’agent a retenu de ce passage.</div>
      )}
      {path.steps.length > 0 && !path.reaches && (
        <div className="inq-by is-missing">La trace ne relie pas ce point à la réponse de départ.</div>
      )}
      {sentences.length > 0 && (
        <>
          <div className="inq-by">
            {supported ? 'le paragraphe dit s’appuyer sur une de ces étapes' : 'cité par le paragraphe, qui dit s’appuyer sur d’autres étapes'}
          </div>
          <div className="inq-step is-answer">
            <span className="inq-label">Dans la réponse</span>
            {sentences.map((s, i) => (
              <PageText key={i} inquiry={inquiry} part={s.part} text={s.text} onOpen={onOpen} terms={false} />
            ))}
          </div>
        </>
      )}
      {path.otherDoors.length > 0 && (
        <>
          <h4>Ce passage a aussi été trouvé par</h4>
          {path.otherDoors.map((c) => (
            <p className="inq-small" key={c.id}>
              <Tool name={c.tool} />{' '}
              {c.tool === 'search'
                ? fr(`« ${c.arguments.query} », rang ${c.returned!.indexOf(passage) + 1}`)
                : c.arguments.start_word
                  ? 'lecture de la suite du passage, trop long pour la recherche'
                  : 'lecture directe'}
            </p>
          ))}
        </>
      )}
      {path.otherUses.length > 0 && (
        <>
          <h4>L’agent s’en est aussi servi pour</h4>
          {path.otherUses.map((u, i) => (
            <p className="inq-small" key={i}>
              {u.step.label}
              {u.step.question && index(inquiry).questions.has(u.step.question) && (
                <>
                  {' sur '}
                  <button type="button" className="inq-link" onClick={() => onOpen({ kind: 'questions', ids: [u.step.question!] })}>
                    {fr(index(inquiry).questions.get(u.step.question)!.text)}
                  </button>
                </>
              )}
              <br />
              {fr(`« ${u.quote} »`)}
            </p>
          ))}
        </>
      )}
      <Legend recomputed={!!door && (wordsTaken(inquiry, door).some((w) => w.source === 'recomputed') || inquiry.computed.terms_said_again[door.id]?.source === 'recomputed')} />
    </div>
  )
}

function Door({ inquiry, call, passage, onOpen }: { inquiry: Inquiry; call: Call; passage: string; onOpen: OnOpen }) {
  const { calls } = index(inquiry)
  if (call.tool !== 'search') {
    const signalled = inquiry.computed.leads_opened[call.id] ?? []
    return (
      <div className={`inq-by ${signalled.length ? 'is-noted' : ''}`}>
        {signalled.map((id) => (
          <p key={id}>
            <Tool name={calls.get(id)!.tool} /> sur <Terms terms={termsBehind(inquiry, [id])} onOpen={onOpen} /> a signalé
            le passage
          </p>
        ))}
        <p>
          <Tool name={call.tool} /> {signalled.length ? 'l’ouvre ensuite' : 'ouvre le passage'}
        </p>
      </div>
    )
  }
  const works = call.arguments.work_ids?.map((w) => inquiry.works[w] ?? w)
  const words = wordsTaken(inquiry, call)
  const declared = words.filter((w) => w.source === 'declared')
  const noted = words.filter((w) => w.source !== 'declared')
  const again = termsSaid(inquiry, call)
  const line = (kind: string, taken: typeof words, says: string) => (
    <div className={`inq-by ${kind}`}>
      {taken.map((w) => (
        <p key={w.call + w.word}>
          <span className="inq-agent">
            {says} « {w.as ?? w.word} »
          </span>{' '}
          {w.as && `forme de « ${w.word} », `}mot rendu par <Tool name={calls.get(w.call)!.tool} /> sur{' '}
          <Terms terms={termsBehind(inquiry, [w.call])} onOpen={onOpen} />
        </p>
      ))}
    </div>
  )
  return (
    <>
      {declared.length > 0 && line('is-declared', declared, 'dit reprendre')}
      {noted.length > 0 && line('is-noted', noted, 'redit')}
      {again.length > 0 && (
        <div className="inq-by is-noted">
          {again.map((t) => (
            <p key={t.term}>
              <span className="inq-agent">redit « {t.as ?? t.term} »</span> terme déjà étudié avec{' '}
              {[...new Set(t.calls.map((c) => calls.get(c)!.tool))].map((tool) => (
                <span key={tool}>
                  <Tool name={tool} />{' '}
                </span>
              ))}
              <Terms terms={[t.term]} onOpen={onOpen} />
            </p>
          ))}
        </div>
      )}
      {words.length === 0 && again.length === 0 && <div className="inq-by" />}
      <div className="inq-step">
        <span className="inq-label">Requête</span>
        {fr(`« ${call.arguments.query} »`)}
      </div>
      <div className="inq-by">
        <Tool name="search" /> {works ? `dans ${works.join(', ')}` : 'dans toutes les œuvres'}, rang{' '}
        {call.returned!.indexOf(passage) + 1} sur {call.returned!.length}
      </div>
    </>
  )
}

/** The text cut where a quote starts or ends; the quotes of the answer win over the others. */
export function MarkedText({ text }: { text: PassageText }) {
  const box = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const first = box.current?.querySelector('mark:not(.is-inquiry)') ?? box.current?.querySelector('mark')
    if (box.current && first) box.current.scrollTop = (first as HTMLElement).offsetTop - 30
  }, [text])
  const cuts = [...new Set([0, text.text.length, ...text.marks.flatMap((m) => [m.start, m.end])])].sort((a, b) => a - b)
  return (
    <>
      {text.marks.length > 0 && (
        <p className="inq-small">
          {text.marks.some((m) => m.kind === 'answer') && <mark>cité dans la réponse</mark>}{' '}
          {text.marks.some((m) => m.kind === 'inquiry') && <mark className="is-inquiry">relevé pendant l’enquête</mark>}
        </p>
      )}
      <div className="inq-text" ref={box}>
        {cuts.slice(0, -1).map((start, i) => {
          const piece = text.text.slice(start, cuts[i + 1])
          const kinds = text.marks.filter((m) => m.start <= start && m.end >= cuts[i + 1]).map((m) => m.kind)
          if (!kinds.length) return <span key={start}>{piece}</span>
          return (
            <mark key={start} className={kinds.includes('answer') ? undefined : 'is-inquiry'}>
              {piece}
            </mark>
          )
        })}
      </div>
    </>
  )
}
