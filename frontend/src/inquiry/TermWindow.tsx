import { useMemo, useState } from 'react'
import { Associations, Neighbours, SortedUses, Specificities, UsesByWork } from './Analyses'
import { Asked, TermFlow } from './TermFlow'
import { ToolNote } from './ToolGuide'
import { flowOf, fr, nodesOf, type Flow } from './model'
import { PATH_TEXT, toolText, type Explanation } from './tools'
import type { Analysed, Analysis, Inquiry, OnOpen, TermView } from './types'
import './inquiry.css'

export interface TermWindowProps {
  inquiry: Inquiry
  term: string
  /** The analysis to show first. */
  view?: TermView
  onOpen: OnOpen
  /** Asked when the trace holds no such analysis: the host computes it. Without it, no button. */
  onCompute?: (analysis: Analysis) => void
  /** What the host computed at the reader's request; the agent never saw it. */
  computed?: Partial<Record<Analysis, Analysed | 'pending' | 'failed'>>
}

const TABS: { id: TermView; name: string; text: Explanation }[] = [
  { id: 'specificities', name: 'Spécificités', text: toolText('lexical_field', 'spécificités') },
  { id: 'neighbours', name: 'Mots voisins', text: toolText('lexical_field', 'mots voisins') },
  { id: 'uses', name: 'Emplois par œuvre', text: toolText('uses_by_work') },
  { id: 'associations', name: 'Associations', text: toolText('cooccurrence') },
  { id: 'types', name: 'Types d’emploi', text: toolText('sort_uses') },
]

/** What the lexical tools gave on a term, and where it led. Key it by term and view. */
export function TermWindow({ inquiry, term, view, onOpen, onCompute, computed }: TermWindowProps) {
  const flow = useMemo(() => flowOf(inquiry, term), [inquiry, term])
  const lexical = (mode: string) =>
    flow.asked.filter((c) => c.tool === 'lexical_field' && (c.arguments.mode ?? 'term') === mode)
  const by = (tool: string) => flow.asked.filter((c) => c.tool === tool)
  const found = {
    specificities: lexical('concept'),
    neighbours: lexical('term'),
    uses: by('uses_by_work'),
    associations: by('cooccurrence'),
    types: by('sort_uses'),
  }
  const led = flow.rows.length > 0
  // A term that led nowhere opens on its first analysis, if the trace holds one
  const [open, setOpen] = useState<'flow' | TermView>(() =>
    view && (view !== 'types' || found.types.length) ? view : led ? 'flow' : (TABS.find((a) => found[a.id].some((c) => c.result))?.id ?? 'flow'),
  )
  // Sorting the uses needs a model and up to 25 s: shown when the agent did it, never computed here
  const tabs = [
    { id: 'flow' as const, name: 'Parcours', text: PATH_TEXT },
    ...TABS.filter((t) => t.id !== 'types' || found.types.length),
  ]
  const current = tabs.find((t) => t.id === open)!
  const draw = (call: Analysed) => {
    switch (open) {
      case 'specificities': return <Specificities call={call} />
      case 'neighbours': return <Neighbours call={call} />
      case 'associations': return <Associations inquiry={inquiry} call={call} term={term} onOpen={onOpen} />
      case 'types': return <SortedUses inquiry={inquiry} call={call} onOpen={onOpen} />
      default: return <UsesByWork inquiry={inquiry} call={call} />
    }
  }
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
      <div role="tabpanel" aria-label={current.name}>
        <ToolNote key={open} text={current.text} />
        {open === 'flow' && (
          <>
            {flow.asked.length > 0 && <Asked inquiry={inquiry} term={term} calls={flow.asked} onOpen={onOpen} />}
            {led ? (
              <>
                <h4 className="inq-next">Ce qui revient ensuite</h4>
                <Back flow={flow} term={term} onOpen={onOpen} />
                <TermFlow inquiry={inquiry} flow={flow} onOpen={onOpen} />
              </>
            ) : (
              <Nowhere inquiry={inquiry} term={term} calls={flow.asked} />
            )}
          </>
        )}
        {recorded.map((c) => (
          <div key={c.id} style={{ marginBottom: 28 }}>
            {!!c.arguments.work_ids?.length && (
              <p className="inq-small">Demandé pour : {c.arguments.work_ids.map((w) => inquiry.works[w] ?? w).join(', ')}.</p>
            )}
            {draw(c)}
          </div>
        ))}
        {open !== 'flow' && !recorded.length && (
          <OnRequest
            asked={found[open].length > 0}
            state={open === 'types' ? undefined : computed?.[open]}
            onCompute={onCompute && open !== 'types' ? () => onCompute(open) : undefined}
            draw={draw}
          />
        )}
      </div>
    </div>
  )
}

/** The words that come back, named once before the rows. */
function Back({ flow, term, onOpen }: { flow: Flow; term: string; onOpen: OnOpen }) {
  const words = [...new Set(flow.rows.flatMap((r) => nodesOf(r, 'word').filter((w) => !w.content.own).map((w) => w.content.word)))]
  const many = flow.questions.length > 1
  return (
    <p className="inq-small">
      {words.length > 0 &&
        fr(`${words.length > 1 ? `${words.length} des mots rendus reviennent` : 'Un des mots rendus revient'} : ${words.join(', ')}. `)}
      {many ? `${flow.questions.length} questions de l’arbre sont` : 'Une question de l’arbre est'} concernée{many && 's'}.{' '}
      <button
        type="button"
        className="inq-link"
        onClick={() =>
          onOpen({ kind: 'questions', ids: flow.questions, reason: `Questions qui reprennent « ${term} » ou ce qui fut rendu pour lui` })
        }
      >
        {many ? 'Les voir' : 'La voir'} dans l’arbre
      </button>
    </p>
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

function Nowhere({ inquiry, term, calls }: { inquiry: Inquiry; term: string; calls: Flow['asked'] }) {
  if (!calls.length) return <p>L’agent n’a interrogé aucun outil sur « {term} ».</p>
  const recorded = calls.every((c) => c.result)
  return (
    <>
      <p>
        {recorded
          ? 'Aucune recherche ne redit ensuite ce mot ni un mot rendu pour lui (les mots que la question de départ contient déjà ne sont pas comptés), et aucun passage signalé n’a été ouvert. L’agent a pu s’en servir autrement : la trace ne le dit pas.'
          : 'Cette trace n’enregistrait pas les réponses de ces outils : on ne peut pas savoir si leurs mots ont été repris.'}
      </p>
      {inquiry.trace.format === undefined && <p className="inq-small">Trace d’un format ancien.</p>}
    </>
  )
}
