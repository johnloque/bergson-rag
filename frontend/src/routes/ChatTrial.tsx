import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import {
  AssistantRuntimeProvider, ComposerPrimitive, MessagePrimitive, ThreadPrimitive,
  unstable_createMessageConverter as createMessageConverter, useAssistantTransportRuntime, useAui, useAuiState,
  type AssistantTransportConnectionMetadata, type DataMessagePartProps, type MessageStatus,
} from '@assistant-ui/react'
import { useQuery } from '@tanstack/react-query'
import { IconLoader2 } from '@tabler/icons-react'
import ReactMarkdown from 'react-markdown'
import { Navigate, useParams, useSearchParams } from 'react-router-dom'
import { API_BASE, ApiError, request } from '../api/client'
import { Reflection, type ReflectionData } from '../components/Reflection'
import { activity } from '../components/reflectionActivity'

// Trial of the chat (src/api/chat_trial.py): the recorded session of an agent replayed to assistant-ui. The server owns
// the thread; this page mirrors it, and may leave and come back while a run goes on.

type Part = { type: 'text'; text: string } | { type: 'data'; name: 'reflection'; data: ReflectionData }
interface Message {
  id: string
  role: 'user' | 'assistant'
  parts: Part[]
  status?: 'running' | 'complete' | 'stopped' | 'failed'
}
export interface ThreadState {
  messages: Message[]
}

const STATUS: Record<NonNullable<Message['status']>, MessageStatus> = {
  running: { type: 'running' },
  complete: { type: 'complete', reason: 'stop' },
  stopped: { type: 'incomplete', reason: 'cancelled' },
  failed: { type: 'incomplete', reason: 'error' },
}

const messages = createMessageConverter((m: Message) => ({
  id: m.id,
  role: m.role,
  content: m.parts,
  ...(m.status && { status: STATUS[m.status] }),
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

const at = (thread: string) => `/chat-trial/${encodeURIComponent(thread)}`

export function ChatTrial() {
  const { threadId } = useParams()
  const [fresh] = useState(() => crypto.randomUUID())
  if (!threadId) return <Navigate to={`/essai-chat/${fresh}`} replace />
  return <Loaded key={threadId} thread={threadId} />
}

function Loaded({ thread }: { thread: string }) {
  const { data, error } = useQuery({
    queryKey: ['chat-trial', thread],
    queryFn: () => request<{ running: boolean; state: ThreadState }>(at(thread)),
    // Read once per visit: from there on the stream is what tells the state.
    staleTime: Infinity,
    gcTime: 0,
    refetchOnReconnect: false,
    retry: false,
  })
  if (error) return <p role="alert" className="p-12">Le fil n’a pas pu être chargé. Vérifiez que l’API est lancée.</p>
  if (!data) return <p className="p-12 text-sm">Chargement…</p>
  return <Thread thread={thread} initial={data.state} running={data.running} />
}

function Thread({ thread, initial, running }: { thread: string; initial: ThreadState; running: boolean }) {
  const [params] = useSearchParams()
  const [problem, setProblem] = useState<string | null>(null)
  const runtime = useAssistantTransportRuntime<ThreadState>({
    protocol: 'assistant-transport',
    initialState: initial,
    api: `${API_BASE}${at(thread)}/send`,
    resumeApi: `${API_BASE}${at(thread)}/resume`,
    headers: { 'Content-Type': 'application/json' },
    converter: convert,
    prepareSendCommandsRequest: ({ commands }) => ({ commands, speed: Number(params.get('vitesse')) || 1 }),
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
      <ThreadPrimitive.Root className="flex h-full flex-col">
        <ThreadPrimitive.Viewport className="min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto max-w-[780px] px-6 py-8">
            <p className="mb-8 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
              Essai : toute question rejoue la même enquête enregistrée. Aucun agent ne répond.
            </p>
            <ThreadPrimitive.Messages>
              {({ message }) => (message.role === 'user' ? <Asked /> : <Answered />)}
            </ThreadPrimitive.Messages>
            {problem && <Problem text={problem} thread={thread} />}
          </div>
        </ThreadPrimitive.Viewport>
        <Composer thread={thread} />
      </ThreadPrimitive.Root>
    </AssistantRuntimeProvider>
  )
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

function Problem({ text, thread }: { text: string; thread: string }) {
  const aui = useAui()
  const resume = useResume()
  const [silent, setSilent] = useState(false)
  const again = async () => {
    setSilent(false)
    try {
      const { running, state } = await request<{ running: boolean; state: ThreadState }>(at(thread))
      if (running) resume()
      else aui.thread.importExternalState(state)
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
const Written = ({ text }: { text: string }) => (
  <div className="my-4 font-serif leading-relaxed [&_p]:mb-3">
    <ReactMarkdown>{text}</ReactMarkdown>
  </div>
)

function Reflected({ data }: DataMessagePartProps<ReflectionData>) {
  const running = useAuiState((s) => s.message.status?.type === 'running' && !s.message.parts.some((p) => p.type === 'text'))
  return <Reflection data={data} running={running} />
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
  const cancelled = useAuiState((s) => s.message.status?.type === 'incomplete' && s.message.status.reason === 'cancelled')
  let note: ReactNode = null
  if (status === 'running') note = <Waiting />
  else if (cancelled) note = 'Enquête arrêtée.'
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

function Composer({ thread }: { thread: string }) {
  const aui = useAui()
  const running = useAuiState((s) => s.thread.isRunning)
  const empty = useAuiState((s) => s.composer.isEmpty)
  const [refused, setRefused] = useState(false)

  // The runtime would hold a message sent during a run until its end, so a remark takes its own route.
  const remark = async () => {
    const text = aui.composer.getState().text.trim()
    if (!text) return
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
  const button = 'rounded-lg px-3 py-2 text-sm font-medium disabled:opacity-40'
  return (
    <div className="mx-auto w-full max-w-[780px] px-6 pb-6">
      {refused && <p role="alert" className="mb-2 text-sm">La remarque n’a pas été envoyée.</p>}
      <ComposerPrimitive.Root className="flex items-end gap-2 rounded-xl border p-2" style={{ borderColor: 'var(--hairline)', background: 'var(--sheet)' }}>
        <ComposerPrimitive.Input
          className="min-h-10 flex-1 resize-none bg-transparent px-2 py-2 outline-none"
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
