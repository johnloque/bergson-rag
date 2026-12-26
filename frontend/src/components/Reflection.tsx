import { createContext, useContext, type ReactNode } from 'react'
import { Cite, Noted } from '../inquiry/bits'
import { VERDICTS, fr, workOf, type Note } from '../inquiry/model'
import { toolName } from '../inquiry/tools'
import type { References } from '../inquiry/references'
import { NoStart, StartsFrom } from '../inquiry/Start'
import type { Inquiry, Move, OnOpen, Start, VerdictValue } from '../inquiry/types'
import { counted } from './reflectionActivity'
import '../inquiry/inquiry.css'

// The reflection of the agent as the server tells it (src/api/reflection.py), each call under the
// question it serves. A passage is told by its id, and shown by its reference.

export type Outcome =
  | { count: number; unit: 'passage' | 'word' | 'work' | 'group' | 'done'; named: string[] }
  | { interrupted: true }
  | { failed: true }
export interface Step {
  tool: string
  about: string
  works: string[]
  mode?: string
  why?: string
  outcome: Outcome | null
}
/** Being written: the server may still refuse it. */
interface Draft {
  draft?: boolean
}
export interface Finding extends Note, Draft {
  kind: Move['kind']
  /** Written once the sub-questions were at work. */
  late: boolean
}
export interface ReflectedQuestion extends Draft {
  id: string
  parent: string | null
  text: string
  type: number | null
  counter: boolean
  /** The work it is about, by its title. */
  work?: string | null
  /** What it starts from; absent from the messages kept before 2026-12-26. */
  start?: Start | null
  hypothesis: string | null
  /** Already told in an earlier message, before a remark. */
  again: boolean
  steps: Step[]
  found: Finding[]
  conclusion: (Note & Draft) | null
  verdict: VerdictValue | null
  verdict_draft?: boolean
}
export interface ReflectionData {
  types: number[]
  questions: ReflectedQuestion[]
  aside: (Note & Draft)[]
  saying: string | null
  /** The passages met so far. */
  passages: References
}

export interface ReflectionProps {
  data: ReflectionData
  /** The inquiry goes on: conclusions may still come. */
  running?: boolean
  /** The references of the whole inquiry, once its trace is at hand. */
  passages?: References
  /** With it, what a question starts from is told in full and can be opened. */
  inquiry?: Inquiry
  /** With it, a click on a passage or a term is told to the host. */
  onOpen?: OnOpen
}

const Host = createContext<{ passages: References; inquiry?: Inquiry; onOpen?: OnOpen }>({ passages: {} })
const Told = ({ text, on }: { text: string; on?: string[] }) => {
  const { passages, onOpen } = useContext(Host)
  return <Noted passages={passages} onOpen={onOpen} text={text} on={on} />
}
const Named = ({ passage }: { passage: string }) => {
  const { passages, onOpen } = useContext(Host)
  return <Cite passages={passages} onOpen={onOpen} passage={passage} />
}

// The typology of the dissect skill (dec-query-typology-graph)
const TYPES: Record<number, string> = {
  1: 'localiser un passage ou un fait',
  2: 'définir un terme',
  3: 'qualifier une notion',
  4: 'suivre une notion d’une œuvre à l’autre',
  5: 'mettre deux notions en rapport',
  6: 'suivre une image',
  7: 'reconstruire un problème ou un argument',
  8: 'confronter à un autre auteur',
  9: 'transposer dans les termes de l’auteur',
}
const UNITS = {
  passage: ['passage', 'passages'], word: ['mot', 'mots'], work: ['œuvre', 'œuvres'], group: ['groupe d’emplois', 'groupes d’emplois'],
} as const
const FOUND: Partial<Record<Move['kind'], string>> = { tension: 'Je bute sur', links: 'Je rapproche', reshapes: 'Je remanie' }

// The hue of what each tool looks at: pine for a search, saffron for Bergson's text, vermilion for words,
// lighter around a word, darker for its uses
const GROUNDS: Record<string, string> = {
  read_span: 'color-mix(in srgb, var(--corpus-bg) 60%, var(--sheet))', lexical_field: 'var(--term-bg)', cooccurrence: 'var(--term-bg)',
  uses_by_work: 'var(--term-bg-2)', sort_uses: 'var(--term-bg-2)',
}

const quiet = { color: 'var(--ink-2)' }

function told(outcome: Outcome | null): string {
  if (!outcome) return 'en cours'
  if ('interrupted' in outcome) return 'interrompu'
  if ('failed' in outcome) return 'sans résultat, l’outil a échoué'
  if (outcome.unit === 'done') return 'fait'
  return `${outcome.count} ${UNITS[outcome.unit][outcome.count > 1 ? 1 : 0]}`
}

function StepLine({ step }: { step: Step }) {
  const named = step.outcome && 'named' in step.outcome ? step.outcome.named : []
  const outcome = step.tool === 'read_span' && named.length ? '' : told(step.outcome)
  const line = (
    <>
      <span className="font-semibold">{toolName(step.tool)}</span>
      {step.tool === 'read_span' && named.length ? (
        <span className="min-w-0 flex-1"><Named passage={named[0]} /></span>
      ) : (
        <span className="min-w-0 flex-1 truncate group-open:whitespace-normal">{fr(step.about)}</span>
      )}
      {outcome && <span className="shrink-0" style={quiet}>{outcome}</span>}
    </>
  )
  const more = step.tool !== 'read_span' && (named.length > 0 || step.works.length > 0 || step.why)
  const ground = { background: GROUNDS[step.tool] ?? 'var(--tool-bg)' }
  const shape = 'flex items-baseline gap-2 rounded px-2 py-1'
  if (!more) return <div className={shape} style={ground} data-step={told(step.outcome)}>{line}</div>
  return (
    <details className="group rounded" style={ground} data-step={told(step.outcome)}>
      <summary className={`${shape} cursor-pointer`}>{line}</summary>
      <div className="px-2 pb-2">
        {step.why && <p>Pour trouver : <Told text={step.why} /></p>}
        {step.works.length > 0 && <p>Dans : {step.works.join(', ')}</p>}
        {named.length > 0 && (
          <ul className={step.outcome && 'unit' in step.outcome && step.outcome.unit === 'word' ? 'flex flex-wrap gap-x-3' : ''}>
            {named.map((name, i) => (
              <li key={i}>{step.tool === 'search' ? <Named passage={name} /> : name}</li>
            ))}
          </ul>
        )}
      </div>
    </details>
  )
}

export const Provisional = () => (
  <span className="ml-1.5 inline-block rounded border border-dashed px-1.5 text-[12px] font-normal whitespace-nowrap" style={{ ...quiet, borderColor: 'var(--ink-3)' }}>
    provisoire
  </span>
)

/** One move of the reflection: what the agent does, in the margin, and what it says. */
function Row({ label, draft, children }: { label: string; draft?: boolean; children: ReactNode }) {
  return (
    <div className="grid gap-x-3 sm:grid-cols-[6.75rem_minmax(0,1fr)]">
      <span className="text-[13px] leading-[1.65] font-semibold" style={{ color: 'var(--agent)' }}>{label}</span>
      <div className="min-w-0">{children}{draft && <Provisional />}</div>
    </div>
  )
}

interface QuestionProps {
  question: ReflectedQuestion
  all: ReflectedQuestion[]
  running: boolean
  /** Type of the question above: told again only when it changes. */
  above?: number | null
}

/** What a question starts from. Not a word on it while the question is being written. */
function From({ question: q, all, running }: Pick<QuestionProps, 'question' | 'all' | 'running'>) {
  const { passages, inquiry, onOpen } = useContext(Host)
  const start = inquiry?.computed.starts[q.id] ?? q.start
  if (!q.parent || q.again || (!start && (running || q.draft))) return null
  if (!start) return <NoStart />
  return (
    <Row label="Je pars">
      <StartsFrom
        short start={start} passages={passages} works={inquiry?.works ?? {}} results={!!inquiry} onOpen={onOpen}
        asked={(id) => all.find((o) => o.id === id)?.text ?? inquiry?.trace.questions.find((o) => o.id === id)?.text}
      />
    </Row>
  )
}

/** A question, and set back under it all that depends on it. Its conclusion rests on its
 *  sub-questions, so it comes after them. */
function Question({ question: q, all, running, above }: QuestionProps) {
  const { inquiry } = useContext(Host)
  const kept = inquiry?.trace.questions.find((o) => o.id === q.id)
  // The messages kept before 2026-12-26 do not name the work
  const work = q.work ?? (inquiry && kept && workOf(inquiry, kept)?.title)
  let asks = 'Je me demande'
  if (q.id === 'q0') asks = 'Question de départ'
  else if (q.again) asks = 'Je reprends'
  else if (q.counter) asks = 'Je cherche ce qui me contredirait'
  const children = all.filter((c) => c.parent === q.id)
  const findings = (late: boolean) =>
    q.found.filter((f) => f.late === late).map((f, i) => <Row key={i} label={FOUND[f.kind] ?? 'Je trouve'} draft={f.draft}><Told text={f.note} on={f.on} /></Row>)
  return (
    <details open className="reflected" data-question={q.id}>
      <summary className="cursor-pointer list-none">
        <span className="flex flex-wrap items-baseline justify-between gap-x-3 text-[13px]">
          <span className="font-semibold" style={{ color: 'var(--agent)' }}>
            {asks}
            {q.type && !q.again && q.type !== above && <span className="font-normal" style={quiet}> : {TYPES[q.type]}</span>}
            {q.draft && <Provisional />}
          </span>
          {q.verdict && q.verdict !== 'open' && <span className={`inq-status is-${q.verdict}`}>hypothèse {VERDICTS[q.verdict]}{q.verdict_draft && <Provisional />}</span>}
        </span>
        <span className="block text-[16px] leading-snug font-semibold text-pretty">
          {fr(q.text)}{work && !q.text.includes(work) && <small className="inq-work"> <em>{work}</em></small>}
        </span>
      </summary>
      <div className="mt-2 ml-1 grid grid-cols-[minmax(0,1fr)] gap-2.5 border-l-2 pl-4" style={{ borderColor: 'var(--hairline)' }}>
        <From question={q} all={all} running={running} />
        {q.hypothesis && <Row label="Je m’attends à"><span style={quiet}><Told text={q.hypothesis} /></span></Row>}
        {q.steps.length > 0 && (
          <Row label="Je cherche">
            <div className="grid grid-cols-[minmax(0,1fr)] gap-1 text-[13.5px]">{q.steps.map((s, i) => <StepLine key={i} step={s} />)}</div>
          </Row>
        )}
        {findings(false)}
        {children.length > 0 && (
          <div className="my-3 grid grid-cols-[minmax(0,1fr)] gap-6">
            {children.map((c) => <Question key={c.id} question={c} all={all} running={running} above={q.type} />)}
          </div>
        )}
        {findings(true)}
        {q.conclusion && <Row label="Je conclus" draft={q.conclusion.draft}><span className="font-medium"><Told text={q.conclusion.note} on={q.conclusion.on} /></span></Row>}
        {!q.conclusion && running && (
          <Row label="Je conclus">
            <span className="inline-block rounded border border-dashed px-2 text-[13.5px]" style={{ ...quiet, borderColor: 'var(--ink-3)' }}>
              Conclusion à venir
            </span>
          </Row>
        )}
      </div>
    </details>
  )
}

/** Folded until the reader opens it: its first line tells how far it has got. */
export function Reflection({ data, running = false, passages = data.passages, inquiry, onOpen }: ReflectionProps) {
  const { types, questions, aside } = data
  const ids = new Set(questions.map((q) => q.id))
  const calls = questions.reduce((n, q) => n + q.steps.length, 0)
  const concluded = questions.filter((q) => q.conclusion).length
  const progress = [
    counted(questions.length, 'question', 'questions'),
    counted(concluded, 'conclusion', 'conclusions'),
    counted(calls, 'recherche ou lecture', 'recherches et lectures'),
  ].join(', ')
  return (
    <Host value={{ passages, inquiry, onOpen }}>
      <details className="inq">
        <summary className="mb-3 text-[13.5px]" style={quiet}>Réflexion de l’agent : {progress}</summary>
        <div className="grid grid-cols-[minmax(0,1fr)] gap-5 text-[14.5px] leading-normal">
          {types.length > 0 && (
            <div className="flex items-baseline gap-2 rounded px-2 py-1 text-[13.5px]" style={{ background: 'var(--agent-bg)' }} data-testid="types">
              <span className="shrink-0 font-semibold">{types.length > 1 ? 'Types de question' : 'Type de question'}</span>{' '}
              <span>{types.map((t) => TYPES[t] ?? t).join(' ; ')}</span>
            </div>
          )}
          {questions.filter((q) => !q.parent || !ids.has(q.parent)).map((q) => <Question key={q.id} question={q} all={questions} running={running} />)}
          {aside.length > 0 && (
            <details style={quiet}>
              <summary className="cursor-pointer">Passages lus et écartés, avec la raison</summary>
              <ul className="mt-1 list-disc pl-5">{aside.map((a, i) => <li key={i}><Told text={a.note} on={a.on} />{a.draft && <Provisional />}</li>)}</ul>
            </details>
          )}
        </div>
      </details>
    </Host>
  )
}
