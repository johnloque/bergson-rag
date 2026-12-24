import { useMemo, useState } from 'react'
import { Neighbours, Specificities, UsesByWork } from './Analyses'
import { TermFlow } from './TermFlow'
import { Legend, Tool } from './bits'
import { flowOf, key, termsOf } from './model'
import type { Analysed, Analysis, Inquiry, OnOpen } from './types'
import './inquiry.css'

export interface TermWindowProps {
  inquiry: Inquiry
  term: string
  onOpen: OnOpen
  /** Asked when the trace holds no such analysis: the host computes it. Without it, no button. */
  onCompute?: (analysis: Analysis) => void
  /** What the host computed at the reader's request; the agent never saw it. */
  computed?: Partial<Record<Analysis, Analysed | 'pending' | 'failed'>>
}

const ANALYSES: { id: Analysis; name: string }[] = [
  { id: 'specificities', name: 'Spécificités' },
  { id: 'neighbours', name: 'Mots voisins' },
  { id: 'uses', name: 'Emplois par œuvre' },
]

/** What the lexical tools gave on a term, and where it led. Key it by term. */
export function TermWindow({ inquiry, term, onOpen, onCompute, computed }: TermWindowProps) {
  const flow = useMemo(() => flowOf(inquiry, term), [inquiry, term])
  const calls = inquiry.trace.calls.filter((c) => termsOf(c).some((t) => key(t) === key(term)))
  const lexical = (mode: string) =>
    calls.filter((c) => c.tool === 'lexical_field' && (c.arguments.mode ?? 'term') === mode)
  const found = {
    specificities: lexical('concept'),
    neighbours: lexical('term'),
    uses: calls.filter((c) => c.tool === 'uses_by_work'),
  }
  const led = flow.questions.length > 0
  // A term that led nowhere opens on its first analysis, if the trace holds one
  const [open, setOpen] = useState<'flow' | Analysis>(() =>
    led ? 'flow' : (ANALYSES.find((a) => found[a.id].some((c) => c.result))?.id ?? 'flow'),
  )
  const tabs = [{ id: 'flow' as const, name: 'Rebonds' }, ...ANALYSES]
  const draw = (call: Analysed) =>
    open === 'specificities' ? <Specificities call={call} />
      : open === 'neighbours' ? <Neighbours call={call} />
        : <UsesByWork inquiry={inquiry} call={call} />
  const recorded = open === 'flow' ? [] : found[open].filter((c) => c.result)
  return (
    <div className="inq">
      <div className="inq-tabs" role="tablist">
        {tabs.map((t) => (
          <button type="button" role="tab" key={t.id} aria-selected={t.id === open} onClick={() => setOpen(t.id)}>
            {t.name}
          </button>
        ))}
      </div>
      <div role="tabpanel" aria-label={tabs.find((t) => t.id === open)!.name}>
        {open === 'flow' && !led && <Nowhere inquiry={inquiry} term={term} calls={calls} />}
        {open === 'flow' && led && (
          <>
            <p>
              Ce terme, ou ce qui fut rendu pour lui, est repris dans{' '}
              {flow.questions.length > 1 ? `${flow.questions.length} questions` : 'une question'} de l’arbre.{' '}
              <button
                type="button"
                className="inq-link"
                onClick={() =>
                  onOpen({ kind: 'questions', ids: flow.questions, reason: `Questions qui reprennent « ${term} » ou ce qui fut rendu pour lui` })
                }
              >
                {flow.questions.length > 1 ? 'Les voir' : 'La voir'} dans l’arbre
              </button>
            </p>
            <TermFlow inquiry={inquiry} term={term} onOpen={onOpen} />
            <Legend recomputed={flow.recomputed} />
          </>
        )}
        {recorded.map((c) => (
          <div key={c.id} style={{ marginBottom: 28 }}>
            {draw(c)}
          </div>
        ))}
        {open !== 'flow' && !recorded.length && (
          <OnRequest
            asked={found[open].length > 0}
            state={computed?.[open]}
            onCompute={onCompute && (() => onCompute(open))}
            draw={draw}
          />
        )}
      </div>
    </div>
  )
}

function OnRequest({ asked, state, onCompute, draw }: {
  asked: boolean
  state?: Analysed | 'pending' | 'failed'
  onCompute?: () => void
  draw: (call: Analysed) => React.ReactNode
}) {
  if (state && typeof state === 'object')
    return (
      <>
        <p className="inq-notice" role="status">
          Calculé à votre demande. {asked ? 'Ce que l’agent avait reçu n’est pas enregistré.' : 'L’agent n’a pas vu ces chiffres.'}
        </p>
        {draw(state)}
      </>
    )
  return (
    <div className="inq-request">
      <p>
        {asked
          ? 'L’agent a demandé cette analyse, mais la réponse de l’outil n’est pas enregistrée dans cette trace.'
          : 'L’agent n’a pas demandé cette analyse pendant l’enquête.'}
      </p>
      {onCompute && (
        <button type="button" className="inq-action" disabled={state === 'pending'} onClick={onCompute}>
          {state === 'pending' ? 'Calcul en cours…' : 'Calculer maintenant'}
        </button>
      )}
      {state === 'failed' && (
        <p role="alert">Le calcul a échoué : le terme est absent du corpus, ou l’API ne répond pas.</p>
      )}
    </div>
  )
}

function Nowhere({ inquiry, term, calls }: { inquiry: Inquiry; term: string; calls: Inquiry['trace']['calls'] }) {
  if (!calls.length) return <p>L’agent n’a interrogé aucun outil lexical sur « {term} ».</p>
  const recorded = calls.every((c) => c.result)
  return (
    <>
      <p>
        {[...new Set(calls.map((c) => c.tool))].map((t) => (
          <span key={t}>
            <Tool name={t} />{' '}
          </span>
        ))}
        {calls.length > 1 ? 'ont été interrogés' : 'a été interrogé'} sur « {term} ».
      </p>
      <p>
        {recorded
          ? 'Aucune requête ne redit ce terme ni un mot rendu pour lui (les mots rendus que la question de départ contient déjà ne sont pas comptés), et aucun passage signalé n’a été ouvert ensuite. L’agent a pu s’en servir autrement : la trace ne le dit pas.'
          : 'Cette trace n’enregistrait pas les réponses des outils lexicaux : on ne peut pas savoir si leurs mots ont été repris.'}
      </p>
      {inquiry.trace.format === undefined && <p className="inq-small">Trace d’un format ancien.</p>}
    </>
  )
}
