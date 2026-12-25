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
import { Link, Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { API_BASE, ApiError, api, request } from '../api/client'
import { InquiryPanel } from '../components/InquiryPanel'
import { Reflection, type ReflectionData } from '../components/Reflection'
import { activity } from '../components/reflectionActivity'
import { AnswerDraft, InquiryAnswer, type Inquiry, type OnOpen, type Target } from '../inquiry'
import { useInquiryTarget, type Opened } from '../state/inquiryTarget'

// The chat (src/api/chat.py). Until an agent answers, the recorded session of one is replayed. The server owns the
// thread; this page mirrors it, and may leave and come back while a run goes on.

type Part = { type: 'text'; text: string } | { type: 'data'; name: 'reflection'; data: ReflectionData }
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
  kind: 'chat' | 'search'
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
  const [failed, setFailed] = useState(false)
  const start = async (message: AppendMessage) => {
    const parts = message.content.filter((p) => p.type === 'text').map(({ text }) => ({ type: 'text', text }))
    const command = { type: 'add-message', message: { id: crypto.randomUUID(), role: 'user', parts } }
    setSending(true)
    setFailed(false)
    try {
      const { conversation_id } = await request<{ conversation_id: number }>('/chat', {
        method: 'POST',
        body: JSON.stringify({ commands: [command], speed: speedOf(params) }),
      })
      void queries.invalidateQueries({ queryKey: ['conversations'] })
      navigate({ pathname: `/c/${conversation_id}`, search: params.toString() }, { replace: true })
    } catch {
      setSending(false)
      setFailed(true)
      runtime.thread.composer.setText(parts.map((p) => p.text).join('\n'))
    }
  }
  const runtime = useExternalStoreRuntime({ messages: NONE, isRunning: false, isDisabled: sending, onNew: start })
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <ThreadPrimitive.Root className="flex h-full flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto max-w-[780px] px-4 py-8 sm:px-6">
            <Trial />
            {failed && (
              <p role="alert" className="my-6 rounded px-3 py-2 text-sm" style={{ background: 'var(--amber-bg)' }}>
                La question n’a pas été envoyée. Vérifiez que l’API est lancée.
              </p>
            )}
          </div>
        </div>
        <Composer />
      </ThreadPrimitive.Root>
    </AssistantRuntimeProvider>
  )
}

/** Null until it is known whether a message can be answered. */
function useAvailable(): boolean | null {
  const { data } = useQuery({ queryKey: ['chat'], queryFn: () => request<{ available: boolean }>('/chat') })
  return data?.available ?? null
}

/** Says what answers, as long as it is not an agent. */
function Trial() {
  const available = useAvailable()
  if (available === null) return null
  return (
    <p className="mb-8 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
      {available ? (
        'Essai : toute question rejoue la même enquête enregistrée. Aucun agent ne répond.'
      ) : (
        <>
          Aucun agent ne répond encore ici, et aucune enquête enregistrée n’est disponible à rejouer. Vous pouvez{' '}
          <Link to="/recherche" className="underline" style={{ color: 'var(--accent)' }}>chercher des passages</Link>.
        </>
      )}
    </p>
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
  // An address from before the chat, when a conversation was a search
  if (data.kind === 'search') return <Navigate to={`/recherche/${thread}`} replace />
  return <Thread thread={thread} initial={data.state} running={data.running} />
}

function Thread({ thread, initial, running }: { thread: string; initial: ThreadState; running: boolean }) {
  const [params] = useSearchParams()
  const target = useInquiryTarget()
  const [problem, setProblem] = useState<string | null>(null)
  const runtime = useAssistantTransportRuntime<ThreadState>({
    protocol: 'assistant-transport',
    initialState: initial,
    api: `${API_BASE}${at(thread)}/send`,
    resumeApi: `${API_BASE}${at(thread)}/resume`,
    headers: { 'Content-Type': 'application/json' },
    converter: convert,
    prepareSendCommandsRequest: ({ commands }) => ({ commands, speed: speedOf(params) }),
    onResponse: () => setProblem(null),
    onError: () => setProblem('La connexion a été coupée. L’enquête continue peut-être sur le serveur.'),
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
                <Trial />
                <ThreadPrimitive.Messages>
                  {({ message }) => (message.role === 'user' ? <Asked /> : <Answered />)}
                </ThreadPrimitive.Messages>
                {problem && <Problem text={problem} thread={thread} onSolved={() => setProblem(null)} />}
              </div>
            </ThreadPrimitive.Viewport>
            <Composer thread={thread} />
          </ThreadPrimitive.Root>
          <Beside {...target} />
        </div>
      </Shown>
    </AssistantRuntimeProvider>
  )
}

/** What is open beside the thread, and how its messages open it. */
const Shown = createContext<{ opened: Opened | null; open: ReturnType<typeof useInquiryTarget>['open'] }>({
  opened: null, open: () => {},
})

function targetOf({ passage, term, questions, reason }: Opened, inquiry: Inquiry): Target | null {
  if (passage && inquiry.passages[passage]) return { kind: 'passage', id: passage }
  if (term) return { kind: 'term', term }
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

function Beside({ opened, open, close, back }: ReturnType<typeof useInquiryTarget>) {
  const { data: inquiry } = useInquiry(opened.trace)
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
  if (!trace || !inquiry) return { missing: isError }
  const onOpen: OnOpen = (target) => open(target, { trace })
  return { inquiry, onOpen, selected: opened?.trace === trace ? targetOf(opened, inquiry) : null }
}

function Written({ text }: { text: string }) {
  const { inquiry, onOpen, selected, missing } = useOpening()
  const passages = useAuiState((s) => {
    const part = s.message.parts.find((p) => p.type === 'data')
    return part?.type === 'data' ? (part.data as ReflectionData).passages : undefined
  })
  return (
    <div className="my-6">
      {inquiry?.trace.answer
        ? <InquiryAnswer inquiry={inquiry} onOpen={onOpen} selected={selected} />
        : <AnswerDraft passages={passages ?? {}} text={text} />}
      {inquiry && (
        <button
          type="button"
          className="flex items-center gap-1.5 text-sm font-medium"
          style={{ color: 'var(--accent)' }}
          onClick={() => onOpen({ kind: 'questions', ids: [] })}
        >
          <IconListTree size={16} aria-hidden /> Voir l’arbre des questions
        </button>
      )}
      {missing && (
        <p className="text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
          La trace de cette enquête n’a pas pu être lue : ses références ne s’ouvrent pas.
        </p>
      )}
    </div>
  )
}

function Reflected({ data }: DataMessagePartProps<ReflectionData>) {
  const running = useAuiState((s) => s.message.status?.type === 'running' && !s.message.parts.some((p) => p.type === 'text'))
  const { inquiry, onOpen } = useOpening()
  return <Reflection data={data} running={running} passages={inquiry?.passages} onOpen={onOpen} />
}

function Asked() {
  return (
    <MessagePrimitive.Root className="my-6 ml-auto w-fit max-w-[85%] rounded-2xl px-4 py-3" style={{ background: 'var(--paper-2)' }}>
      <MessagePrimitive.Parts components={{ Text: Plain }} />
    </MessagePrimitive.Root>
  )
}

function Answered() {
  const status = useAuiState((s) => s.message.status?.type)
  const cut = useAuiState((s) => (s.message.status?.type === 'incomplete' ? s.message.status.reason : null))
  let note: ReactNode = null
  if (status === 'running') note = <Waiting />
  else if (cut === 'cancelled') note = 'Enquête arrêtée.'
  else if (cut === 'other')
    note = 'Enquête interrompue par un redémarrage du serveur. Un nouveau message la reprend du début.'
  else if (status === 'incomplete') note = 'Enquête interrompue par une erreur.'
  return (
    <MessagePrimitive.Root className="my-6" data-status={status}>
      <MessagePrimitive.Parts components={{ Text: Written, data: { by_name: { reflection: Reflected } } }} />
      {note && <p role="status" className="mt-3 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>{note}</p>}
    </MessagePrimitive.Root>
  )
}

/** The agent may be silent for a minute: says that it is not a failure. */
function Waiting() {
  // Any change of the message is a sign of life
  const size = useAuiState((s) => JSON.stringify(s.message.parts).length)
  const doing = useAuiState((s) => {
    if (s.message.parts.some((p) => p.type === 'text')) return 'Rédaction de la réponse'
    const part = s.message.parts.find((p) => p.type === 'data')
    return part?.type === 'data' ? activity(part.data as ReflectionData) : 'L’agent lit la question'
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
  const available = useAvailable()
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
  if (available === false) return null
  const button = 'rounded-lg px-3 py-2 text-sm font-medium disabled:opacity-40'
  return (
    <div className="mx-auto w-full max-w-[780px] px-4 pb-4 sm:px-6 sm:pb-6">
      {refused && <p role="alert" className="mb-2 text-sm">La remarque n’a pas été envoyée.</p>}
      <ComposerPrimitive.Root className="flex flex-wrap items-end justify-end gap-2 rounded-xl border p-2" style={{ borderColor: 'var(--hairline)', background: 'var(--sheet)' }}>
        <ComposerPrimitive.Input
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
