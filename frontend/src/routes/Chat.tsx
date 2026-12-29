import { createContext, useContext, useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import {
  AssistantRuntimeProvider, ComposerPrimitive, MessagePrimitive, ThreadPrimitive,
  unstable_createMessageConverter as createMessageConverter, useAssistantTransportRuntime, useAui, useAuiState,
  useExternalStoreRuntime,
  type AppendMessage, type AssistantTransportConnectionMetadata, type DataMessagePartProps, type MessageStatus,
  type ThreadMessage,
} from '@assistant-ui/react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { IconListTree, IconLoader2 } from '@tabler/icons-react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { API_BASE, ApiError, api, request } from '../api/client'
import { type AgentRun, type Engine, engineName, problemIn, problemText, runLine } from '../components/agentRun'
import { InquiryPanel, PassagePanel } from '../components/InquiryPanel'
import { Provisional, Reflection, type ReflectionData } from '../components/Reflection'
import { activity } from '../components/reflectionActivity'
import { AnswerDraft, InquiryAnswer, type Inquiry, type OnOpen, type Target } from '../inquiry'
import { useInquiryTarget, type Opened } from '../state/inquiryTarget'

// The chat (src/api/chat.py), answered by the user's Claude Code or by the replay of a recorded session: the page says
// which. The server owns the thread; this page mirrors it, and may leave and come back while a run goes on.

type Part =
  | { type: 'text'; text: string }
  | { type: 'data'; name: 'reflection'; data: ReflectionData }
  | { type: 'data'; name: 'run'; data: AgentRun }
  | { type: 'data'; name: 'said'; data: { text: string } }
interface Message {
  id: string
  role: 'user' | 'assistant'
  parts: Part[]
  status?: 'running' | 'complete' | 'stopped' | 'failed' | 'interrupted'
  /** The inquiry an answer comes from. */
  trace_id?: string | null
}
export interface ThreadState {
  messages: Message[]
}

const STATUS: Record<NonNullable<Message['status']>, MessageStatus> = {
  running: { type: 'running' },
  complete: { type: 'complete', reason: 'stop' },
  stopped: { type: 'incomplete', reason: 'cancelled' },
  failed: { type: 'incomplete', reason: 'error' },
  interrupted: { type: 'incomplete', reason: 'other' },
}

const messages = createMessageConverter((m: Message) => ({
  id: m.id,
  role: m.role,
  content: m.parts,
  ...(m.status && { status: STATUS[m.status] }),
  metadata: { custom: { trace: m.trace_id ?? null } },
}))

// Outside the component: a new function on each render would convert the whole thread again.
function convert(state: ThreadState, { pendingCommands, isSending }: AssistantTransportConnectionMetadata) {
  const known = new Set(state.messages.map((m) => m.id))
  const pending = pendingCommands.flatMap((c): Message[] =>
    c.type === 'add-message' && c.message.role === 'user' && c.message.id && !known.has(c.message.id)
      ? [{ id: c.message.id, role: 'user', parts: c.message.parts.filter((p) => p.type === 'text') }]
      : [],
  )
  return { messages: messages.toThreadMessages([...state.messages, ...pending], isSending), isRunning: isSending }
}

const at = (thread: string) => `/chat/${encodeURIComponent(thread)}`
const speedOf = (params: URLSearchParams) => Number(params.get('vitesse')) || 1
interface Kept {
  running: boolean
  state: ThreadState
}

const NONE: ThreadMessage[] = []

/** A thread that has no message yet. The first one makes it, on the server, and the page moves to its address. */
export function NewChat() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const queries = useQueryClient()
  const [sending, setSending] = useState(false)
  const [failed, setFailed] = useState<string | null>(null)
  const start = async (message: AppendMessage) => {
    const parts = message.content.filter((p) => p.type === 'text').map(({ text }) => ({ type: 'text', text }))
    const command = { type: 'add-message', message: { id: crypto.randomUUID(), role: 'user', parts } }
    setSending(true)
    setFailed(null)
    try {
      const { conversation_id } = await request<{ conversation_id: number }>('/chat', {
        method: 'POST',
        body: JSON.stringify({ commands: [command], speed: speedOf(params) }),
      })
      void queries.invalidateQueries({ queryKey: ['conversations'] })
      navigate({ pathname: `/c/${conversation_id}`, search: params.toString() }, { replace: true })
    } catch (e) {
      setSending(false)
      setFailed(problemText(problemIn(e)) ?? 'La question n’a pas été envoyée. Vérifiez que l’API est lancée.')
      runtime.thread.composer.setText(parts.map((p) => p.text).join('\n'))
    }
  }
  const runtime = useExternalStoreRuntime({ messages: NONE, isRunning: false, isDisabled: sending, onNew: start })
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <ThreadPrimitive.Root className="flex h-full flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto max-w-[780px] px-4 py-8 sm:px-6">
            <Answering />
            {failed && (
              <p role="alert" className="my-6 rounded px-3 py-2 text-sm" style={{ background: 'var(--amber-bg)' }}>
                {failed}
              </p>
            )}
          </div>
        </div>
        <Composer />
      </ThreadPrimitive.Root>
    </AssistantRuntimeProvider>
  )
}

/** Null until it is known. */
function useEngine(): Engine | null {
  const { data } = useQuery({ queryKey: ['chat'], queryFn: () => request<Engine>('/chat') })
  return data ?? null
}

/** No message can be answered, whatever the user does on this page. */
const isSilent = ({ problem }: Engine) => problem === 'no_engine' || problem === 'no_session'

/** Says what answers, and what keeps it from answering. */
function Answering() {
  const engine = useEngine()
  if (engine === null) return null
  if (isSilent(engine))
    return (
      <p className="mb-8 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
        {engine.problem === 'no_session' ? 'Aucune enquête enregistrée n’est disponible à rejouer.' : 'Aucun agent n’est réglé pour répondre ici.'}{' '}
        Vos conversations restent lisibles.
      </p>
    )
  const problem = problemText(engine.problem)
  return (
    <>
      <p className="mb-8 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
        {engineName(engine)}
        {engine.engine === 'replay' && ' : toute question donne la même, aucun agent ne répond ni ne lit les remarques.'}
      </p>
      {problem && <p role="alert" className="my-6 rounded px-3 py-2 text-sm" style={{ background: 'var(--amber-bg)' }}>{problem}</p>}
    </>
  )
}

export function Chat() {
  const { conversationId = '' } = useParams()
  return <Loaded key={conversationId} thread={conversationId} />
}

function Loaded({ thread }: { thread: string }) {
  const { data, error } = useQuery({
    queryKey: ['chat', thread],
    queryFn: () => request<Kept>(at(thread)),
    // Read once per visit: from there on the stream is what tells the state.
    staleTime: Infinity,
    gcTime: 0,
    refetchOnReconnect: false,
    retry: false,
  })
  if (error) {
    const gone = error instanceof ApiError && error.status === 404
    return (
      <p role="alert" className="p-12">
        {gone ? 'Cette conversation n’existe pas.' : 'La conversation n’a pas pu être chargée. Vérifiez que l’API est lancée.'}
      </p>
    )
  }
  if (!data) return <p className="p-12 text-sm">Chargement…</p>
  return <Thread thread={thread} initial={data.state} running={data.running} />
}

function Thread({ thread, initial, running }: { thread: string; initial: ThreadState; running: boolean }) {
  const [params] = useSearchParams()
  const target = useInquiryTarget()
  const [problem, setProblem] = useState<string | null>(null)
  const [refusal, setRefusal] = useState<string | null>(null)
  const queries = useQueryClient()
  const runtime = useAssistantTransportRuntime<ThreadState>({
    protocol: 'assistant-transport',
    initialState: initial,
    api: `${API_BASE}${at(thread)}/send`,
    resumeApi: `${API_BASE}${at(thread)}/resume`,
    headers: { 'Content-Type': 'application/json' },
    converter: convert,
    prepareSendCommandsRequest: ({ commands }) => ({ commands, speed: speedOf(params) }),
    onResponse: () => {
      setProblem(null)
      setRefusal(null)
      void queries.invalidateQueries({ queryKey: ['chat'], exact: true })
    },
    onError: (error, { commands }) => {
      const refused = problemText(problemIn(error))
      if (!refused) return setProblem('La connexion a été coupée. L’enquête continue peut-être sur le serveur.')
      setRefusal(refused)
      // Nothing was kept: the message goes back to be sent again
      const texts = commands.flatMap((c) => (c.type === 'add-message' ? c.message.parts : [])).flatMap((p) => (p.type === 'text' ? [p.text] : []))
      if (texts.length && !runtime.thread.composer.getState().text) runtime.thread.composer.setText(texts.join('\n'))
    },
    // Whatever stops the reading here (button, Escape) also stops the run on the server.
    onCancel: async ({ updateState, error }) => {
      if (error) return
      try {
        const state = await request<ThreadState>(`${at(thread)}/stop`, { method: 'POST' })
        updateState(() => state)
      } catch (e) {
        if (!(e instanceof ApiError && e.status === 409)) setProblem('L’arrêt n’est pas parvenu au serveur.')
      }
    },
  })
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <ResumeOnce when={running} />
      <Shown value={{ opened: target.opened, open: target.open }}>
        <div className="flex h-full items-start">
          <ThreadPrimitive.Root className="flex h-full min-w-0 flex-1 flex-col">
            <ThreadPrimitive.Viewport className="min-h-0 flex-1 overflow-y-auto">
              <div className="mx-auto max-w-[780px] px-4 py-8 sm:px-6">
                <Answering />
                <ThreadPrimitive.Messages>
                  {({ message }) => (message.role === 'user' ? <Asked /> : <Answered />)}
                </ThreadPrimitive.Messages>
                <TakeUp thread={thread} />
                {refusal && (
                  <p role="alert" className="my-6 rounded px-3 py-2 text-sm" style={{ background: 'var(--amber-bg)' }}>
                    {refusal} Votre message n’a pas été envoyé.
                  </p>
                )}
                {problem && <Problem text={problem} thread={thread} onSolved={() => setProblem(null)} />}
              </div>
            </ThreadPrimitive.Viewport>
            <Composer thread={thread} />
          </ThreadPrimitive.Root>
          <Beside thread={thread} {...target} />
        </div>
      </Shown>
    </AssistantRuntimeProvider>
  )
}

/** What is open beside the thread, and how its messages open it. */
const Shown = createContext<{ opened: Opened | null; open: ReturnType<typeof useInquiryTarget>['open'] }>({
  opened: null, open: () => {},
})

function targetOf({ passage, term, view, questions, reason }: Opened, inquiry: Inquiry): Target | null {
  if (passage && inquiry.passages[passage]) return { kind: 'passage', id: passage }
  if (term) return { kind: 'term', term, view }
  return questions && { kind: 'questions', ids: questions, reason }
}

function useInquiry(trace: string | null) {
  return useQuery({
    queryKey: ['trace', trace],
    queryFn: () => api.getTrace(trace!),
    enabled: trace !== null,
    // A trace once finished never changes, but its pages may have been missing
    staleTime: ({ state }) => (state.data?.passages_available ? Infinity : 0),
    retry: false,
  })
}

function Beside({ thread, opened, open, close, back }: ReturnType<typeof useInquiryTarget> & { thread: string }) {
  const { data: inquiry, isError } = useInquiry(opened.trace)
  const passages = useAuiState((s) => passagesMet(s.thread.messages))
  // Without a trace that holds it, a passage opens on its text alone
  const alone = !opened.trace || isError || (inquiry && !inquiry.passages[opened.passage ?? ''])
  if (opened.passage && alone)
    return <PassagePanel thread={thread} passage={opened.passage} passages={passages} onClose={close} onBack={back} />
  const target = inquiry && targetOf(opened, inquiry)
  if (!inquiry || !target) return null
  const follow: OnOpen = (next) => open(next, { trace: inquiry.trace.trace_id })
  return <InquiryPanel inquiry={inquiry} target={target} onOpen={follow} onClose={close} onBack={back} reveal={opened.key} />
}

function useResume() {
  const aui = useAui()
  return () => aui.thread.resumeRun({ parentId: aui.thread.getState().messages.at(-1)?.id ?? null })
}

/** Follows again a run found in progress when the page opens. */
function ResumeOnce({ when }: { when: boolean }) {
  const loading = useAuiState((s) => s.thread.isLoading)
  const resume = useResume()
  const done = useRef(false)
  useEffect(() => {
    if (!when || loading || done.current) return
    done.current = true
    resume()
  })
  return null
}

function Problem({ text, thread, onSolved }: { text: string; thread: string; onSolved: () => void }) {
  const aui = useAui()
  const resume = useResume()
  const [silent, setSilent] = useState(false)
  const again = async () => {
    setSilent(false)
    try {
      const { running, state } = await request<Kept>(at(thread))
      if (running) return resume()
      aui.thread.importExternalState(state)
      onSolved()
    } catch {
      setSilent(true)
    }
  }
  return (
    <p role="alert" className="my-6 rounded px-3 py-2 text-sm" style={{ background: 'var(--amber-bg)' }}>
      {text} {silent && 'Le serveur ne répond pas. '}
      <button type="button" className="underline" onClick={again}>
        Reprendre
      </button>
    </p>
  )
}

/** Kept for the message that resumes: words of the user like any other, that the agent reads. */
const YES = 'Oui, reprends l’enquête là où elle en était.'

/** After a stop or a failure, asks whether to go on from what was done. Asked by the page: the agent, whom it would
 *  cost to call, is only told with the next message. A message of another kind is sent as ever. */
function TakeUp({ thread }: { thread: string }) {
  const aui = useAui()
  const engine = useEngine()
  const [silent, setSilent] = useState(false)
  const asks = useAuiState((s) => {
    const last = s.thread.messages.at(-1)
    if (s.thread.isRunning || last?.role !== 'assistant' || last.status?.type !== 'incomplete') return false
    const run = runOf(last.content)
    return Boolean(run?.session && run.unfinished && !run.declined)
  })
  if (!asks || engine?.engine !== 'claude') return null
  const no = async () => {
    try {
      aui.thread.importExternalState(await request<ThreadState>(`${at(thread)}/decline`, { method: 'POST' }))
    } catch {
      setSilent(true)
    }
  }
  const button = 'rounded-lg px-4 py-1.5 text-sm font-medium'
  return (
    <div role="group" aria-labelledby="take-up" className="my-6 flex flex-wrap items-center gap-2 rounded-xl border px-4 py-3" style={{ borderColor: 'var(--hairline)', background: 'var(--sheet)' }}>
      <p id="take-up" className="mr-2">Voulez-vous que je reprenne l’enquête à partir de ce qui a déjà été fait ?</p>
      <button type="button" className={button} style={{ background: 'var(--accent)', color: 'white' }} onClick={() => aui.thread.append(YES)}>Oui</button>
      <button type="button" className={button} style={{ background: 'var(--tool-bg)' }} onClick={no}>Non</button>
      {silent && <p role="alert" className="text-sm">Le serveur ne répond pas.</p>}
    </div>
  )
}

/** A part of a message by its name, as the runtime gives them. */
type Given = readonly { type: string; name?: string; data?: unknown }[]
const dataOf = (parts: Given, name: string) => parts.find((p) => p.type === 'data' && p.name === name)?.data
const runOf = (parts: Given) => dataOf(parts, 'run') as AgentRun | undefined
const reflectionOf = (parts: Given) => dataOf(parts, 'reflection') as ReflectionData | undefined

/** The passages named anywhere in the thread: the same object as long as they are the same. Hovering a message changes
 *  the thread, and drawing its text again under the pointer would lose the click. */
const passagesMet = (() => {
  let last: ReflectionData['passages'][] = []
  let all: ReflectionData['passages'] = {}
  return (messages: readonly ThreadMessage[]) => {
    const found = messages.map((m) => reflectionOf(m.content)?.passages).filter((p) => p !== undefined)
    if (found.length !== last.length || found.some((f, i) => f !== last[i])) {
      last = found
      all = Object.assign({}, ...found)
    }
    return all
  }
})()

const Plain = ({ text }: { text: string }) => <p className="whitespace-pre-wrap">{text}</p>

/** The trace of a message whose inquiry is finished. One closed by a remark is, once the messages under it are. */
function useFinishedTrace(): string | null {
  return useAuiState((s) => {
    const later = s.thread.messages.slice(s.message.index).filter((m) => m.role === 'assistant')
    const end = later.find((m) => m.status?.type !== 'complete' || m.content.some((p) => p.type === 'text'))
    return end?.status?.type === 'complete' ? ((s.message.metadata.custom.trace as string | null) ?? null) : null
  })
}

/** The inquiry a message comes from, once it is finished, and what a click on it opens. */
function useOpening() {
  const trace = useFinishedTrace()
  const { opened, open } = useContext(Shown)
  const { data: inquiry, isError } = useInquiry(trace)
  const onOpen: OnOpen = (target) => open(target, trace ? { trace } : {})
  if (!trace || !inquiry) return { missing: isError, onOpen }
  return { inquiry, onOpen, selected: opened?.trace === trace ? targetOf(opened, inquiry) : null }
}

function Written({ text }: { text: string }) {
  const { inquiry, onOpen, selected, missing } = useOpening()
  // A reply names passages met in the inquiry above it
  const passages = useAuiState((s) => passagesMet(s.thread.messages))
  const draft = useAuiState((s) => runOf(s.message.parts)?.draft)
  // The messages kept before the part `run` all came from a trace
  const answered = useAuiState((s) => runOf(s.message.parts)?.answered ?? !runOf(s.message.parts))
  const partial = useAuiState((s) => runOf(s.message.parts)?.partial_page)
  return (
    <div className="my-6">
      {partial && (
        <p className="mb-2 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
          L’agent n’a enregistré que le début de sa page avec l’enquête. Voici sa réponse entière, telle qu’il l’a donnée ensuite.
        </p>
      )}
      {draft && <p className="mb-2 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>Réponse en cours d’écriture <Provisional /></p>}
      {answered && !partial && inquiry?.trace.answer
        ? <InquiryAnswer inquiry={inquiry} onOpen={onOpen} selected={selected} />
        : <AnswerDraft passages={inquiry ? { ...passages, ...inquiry.passages } : passages} text={text} onOpen={onOpen} />}
      {answered && inquiry && (
        <button
          type="button"
          className="flex items-center gap-1.5 text-sm font-medium"
          style={{ color: 'var(--accent)' }}
          onClick={() => onOpen({ kind: 'questions', ids: [] })}
        >
          <IconListTree size={16} aria-hidden /> Voir l’arbre des questions
        </button>
      )}
      {answered && missing && (
        <p className="text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
          La trace de cette enquête n’a pas pu être lue : ses références ouvrent le texte, sans le chemin qui y a mené.
        </p>
      )}
    </div>
  )
}

function Reflected({ data }: DataMessagePartProps<ReflectionData>) {
  const running = useAuiState((s) => s.message.status?.type === 'running' && !s.message.parts.some((p) => p.type === 'text'))
  const { inquiry, onOpen } = useOpening()
  return <Reflection data={data} running={running} passages={inquiry?.passages} inquiry={inquiry} onOpen={onOpen} />
}

/** What the agent said before going on to search. */
function Said({ data }: DataMessagePartProps<{ text: string }>) {
  const passages = useAuiState((s) => passagesMet(s.thread.messages))
  const { onOpen } = useOpening()
  return <div className="my-4"><AnswerDraft passages={passages} text={data.text} onOpen={onOpen} /></div>
}

function Asked() {
  return (
    <MessagePrimitive.Root className="my-6 ml-auto w-fit max-w-[85%] rounded-2xl px-4 py-3" style={{ background: 'var(--paper-2)' }}>
      <MessagePrimitive.Parts components={{ Text: Plain }} />
    </MessagePrimitive.Root>
  )
}

// Told around the message, not where it stands among its parts
const Hidden = () => null

function Answered() {
  const status = useAuiState((s) => s.message.status?.type)
  const run = useAuiState((s) => runOf(s.message.parts))
  const cut = useAuiState((s) => (s.message.status?.type === 'incomplete' ? s.message.status.reason : null))
  let note: ReactNode = null
  if (status === 'running') note = <Waiting />
  else if (cut === 'cancelled') note = 'Enquête arrêtée.'
  else if (cut === 'other') {
    note = 'Enquête interrompue par un redémarrage du serveur.'
    if (!run?.session) note += ' Un nouveau message la reprend du début.'
  } else if (status === 'incomplete')
    note = `${problemText(run?.problem) ?? 'Enquête interrompue par une erreur.'}${run?.detail ? ` (${run.detail})` : ''}`
  return (
    <MessagePrimitive.Root className="my-6" data-status={status}>
      {run?.remark && <p className="mb-3 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>Remarque lue par l’agent.</p>}
      <MessagePrimitive.Parts components={{ Text: Written, data: { by_name: { reflection: Reflected, run: Hidden, said: Said } } }} />
      {run?.waiting?.map((remark) => (
        <div key={remark.id} className="my-4 ml-auto w-fit max-w-[85%] rounded-2xl border border-dashed px-4 py-3" style={{ borderColor: 'var(--ink-3)' }}>
          <Plain text={remark.parts.map((p) => p.text).join('\n')} />
          <p className="mt-1 text-[13px]" style={{ color: 'var(--ink-2)' }}>
            {status === 'running' ? 'En attente : l’agent la lira après ce qu’il est en train de faire.' : 'L’agent n’a pas lu cette remarque.'}
          </p>
        </div>
      ))}
      {note && <p role="status" className="mt-3 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>{note}</p>}
      {run?.declined && <p className="mt-1 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>Vous avez choisi de ne pas la reprendre.</p>}
      {status !== 'running' && run?.seconds !== undefined && <p className="mt-2 text-[13px]" style={{ color: 'var(--ink-2)' }}>{runLine(run)}</p>}
    </MessagePrimitive.Root>
  )
}

/** The agent may be silent for a minute: says that it is not a failure. */
function Waiting() {
  // Any change of the message is a sign of life
  const size = useAuiState((s) => JSON.stringify(s.message.parts).length)
  const doing = useAuiState((s) => {
    if (s.message.parts.some((p) => p.type === 'text')) return 'Rédaction de la réponse'
    const told = reflectionOf(s.message.parts)
    return told ? activity(told) : 'L’agent lit votre message'
  })
  const [seconds, setSeconds] = useState(0)
  const [seen, setSeen] = useState(size)
  if (seen !== size) {
    setSeen(size)
    setSeconds(0)
  }
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(timer)
  }, [size])
  return (
    <span className="flex items-center gap-2">
      <IconLoader2 size={15} className="shrink-0 animate-spin motion-reduce:animate-none" aria-hidden />
      <span className="min-w-0 truncate">{doing}</span>
      {/* Not read aloud at every second */}
      {seconds > 4 && <span className="shrink-0" aria-hidden>il y a {seconds} s</span>}
    </span>
  )
}

/** Without a thread, the first message is what makes one. */
function Composer({ thread }: { thread?: string }) {
  const aui = useAui()
  const engine = useEngine()
  const running = useAuiState((s) => s.thread.isRunning)
  const empty = useAuiState((s) => s.composer.isEmpty)
  const [refused, setRefused] = useState(false)

  // The runtime would hold a message sent during a run until its end, so a remark takes its own route.
  const remark = async () => {
    const text = aui.composer.getState().text.trim()
    if (!text || !thread) return
    setRefused(false)
    aui.composer.setText('')
    try {
      await request<void>(`${at(thread)}/remarks`, {
        method: 'POST',
        body: JSON.stringify({ id: crypto.randomUUID(), role: 'user', parts: [{ type: 'text', text }] }),
      })
    } catch (e) {
      if (!aui.composer.getState().text) aui.composer.setText(text)
      // The run ended meanwhile: the runtime sends it as a message of its own once the stream is closed.
      if (e instanceof ApiError && e.status === 409) aui.composer.send()
      else setRefused(true)
    }
  }
  const onKeyDown = (e: KeyboardEvent) => {
    if (!running || e.key !== 'Enter' || e.shiftKey || e.nativeEvent.isComposing) return
    e.preventDefault()
    void remark()
  }
  if (engine && isSilent(engine)) return null
  const button = 'rounded-lg px-3 py-2 text-sm font-medium disabled:opacity-40'
  return (
    <div className="mx-auto w-full max-w-[780px] px-4 pb-4 sm:px-6 sm:pb-6">
      {refused && <p role="alert" className="mb-2 text-sm">La remarque n’a pas été envoyée.</p>}
      <ComposerPrimitive.Root className="flex flex-wrap items-end justify-end gap-2 rounded-xl border p-2" style={{ borderColor: 'var(--hairline)', background: 'var(--sheet)' }}>
        <ComposerPrimitive.Input
          autoFocus
          className="max-h-40 min-h-10 min-w-0 flex-[1_1_14rem] resize-none bg-transparent px-2 py-2 outline-none"
          placeholder={running ? 'Ajouter une remarque' : 'Poser une question'}
          onKeyDown={onKeyDown}
          // Escape would stop a run that costs money: only the button does.
          cancelOnEscape={false}
        />
        {running ? (
          <>
            <button type="button" className={button} disabled={empty} onClick={remark} style={{ background: 'var(--tool-bg)' }}>
              Envoyer la remarque
            </button>
            <ComposerPrimitive.Cancel className={button} style={{ background: 'var(--red-bg)', color: 'var(--red)' }}>
              Arrêter
            </ComposerPrimitive.Cancel>
          </>
        ) : (
          <ComposerPrimitive.Send className={button} style={{ background: 'var(--accent)', color: 'white' }}>
            Envoyer
          </ComposerPrimitive.Send>
        )}
      </ComposerPrimitive.Root>
    </div>
  )
}
