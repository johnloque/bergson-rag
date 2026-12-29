import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import { afterEach, beforeAll, expect, it, vi } from 'vitest'
import type { AgentRun, Engine } from '../components/agentRun'
import type { Outcome } from '../components/Reflection'
import { question } from '../components/reflectionFixture'
import { inquiry } from '../inquiry/fixture'
import { Chat, NewChat, type ThreadState } from './Chat'

beforeAll(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  Element.prototype.scrollTo = () => {}
})
afterEach(() => vi.restoreAllMocks())

const asked: ThreadState['messages'][number] = { id: 'u1', role: 'user', parts: [{ type: 'text', text: 'Que montre le phare ?' }] }
const reflection = (outcome: Outcome | null): ThreadState['messages'][number]['parts'][number] => ({
  type: 'data', name: 'reflection', data: { types: [2], questions: [question({ steps: [{ tool: 'search', about: 'phare', works: [], outcome }] })], aside: [], saying: null, passages: inquiry().passages },
})
const running: ThreadState = { messages: [asked, { id: 'a1', role: 'assistant', status: 'running', parts: [reflection(null)] }] }
const stopped: ThreadState = { messages: [asked, { id: 'a1', role: 'assistant', status: 'stopped', parts: [reflection({ interrupted: true })] }] }

interface Kept { running?: boolean; state?: ThreadState }

function Here() {
  const { pathname, search } = useLocation()
  return <output>{pathname + search}</output>
}
const here = () => document.querySelector('output')!.textContent

/** An API whose stream stays open after the state it is given. */
function serve(thread: Kept, { at = '/c/7', engine = { engine: 'replay', model: null, problem: null } as Engine, refuses = '', trace = inquiry() as object | null } = {}) {
  const calls: { path: string; body: unknown }[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, init) => {
    const path = String(url).split('/').pop()!
    calls.push({ path, body: init?.body ? JSON.parse(String(init.body)) : undefined })
    if (refuses && init?.method === 'POST') return Response.json({ detail: refuses }, { status: 503 })
    if (path === 'chat' && init?.method === 'POST') return Response.json({ conversation_id: 7 }, { status: 201 })
    if (path === 'chat') return Response.json(engine)
    if (path === '7') return Response.json({ running: false, state: { messages: [] }, ...thread })
    if (path === 't-20260101-00000001') return trace ? Response.json(trace) : Response.json({}, { status: 404 })
    if (String(url).includes('/7/passages/')) return Response.json({ passage_id: path, text: 'Il éclaire la mer.', marks: [{ kind: 'answer', start: 3, end: 17 }] })
    if (path === 'decline') return Response.json(cut({ declined: true }))
    if (path === 'stop') return Response.json(stopped)
    if (path === 'remarks') return new Response(null, { status: 204 })
    const operations = [{ type: 'set', path: [], value: running }]
    return new Response(
      new ReadableStream({
        start: (c) => {
          c.enqueue(new TextEncoder().encode(`data: ${JSON.stringify({ type: 'update-state', path: [], operations })}\n\n`))
          init?.signal?.addEventListener('abort', () => c.error(init.signal!.reason))
        },
      }),
      { headers: { 'Content-Type': 'text/event-stream' } },
    )
  })
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[at]}>
        <Routes>
          <Route path="/new" element={<NewChat />} />
          <Route path="/c/:conversationId" element={<Chat />} />
        </Routes>
        <Here />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return (path: string) => calls.filter((c) => c.path === path && (path !== 'chat' || c.body))
}

it('shows the steps as they come, and stops the run on the server', async () => {
  const sent = serve({})
  await userEvent.type(await screen.findByPlaceholderText('Poser une question'), 'Que montre le phare ?{Enter}')
  expect(await screen.findByText('en cours')).toBeInTheDocument()
  expect(sent('send')[0].body).toMatchObject({ commands: [{ type: 'add-message', message: { role: 'user' } }] })
  await userEvent.click(screen.getByRole('button', { name: 'Arrêter' }))
  expect(await screen.findByText('Enquête arrêtée.')).toBeInTheDocument()
  expect(screen.getByText('interrompu')).toBeInTheDocument()
  expect(sent('stop')).toHaveLength(1)
})

it('takes what is typed at once on a new conversation, without a click', async () => {
  serve({}, { at: '/new' })
  await waitFor(() => expect(screen.getByPlaceholderText('Poser une question')).toHaveFocus())
})

it('follows a run found in progress, and sends a remark without waiting for its end', async () => {
  const sent = serve({ running: true })
  const field = await screen.findByPlaceholderText('Ajouter une remarque')
  await waitFor(() => expect(sent('resume')).toHaveLength(1))
  await userEvent.type(field, 'Et la mer ?{Enter}')
  await waitFor(() => expect(sent('remarks')[0].body).toMatchObject({ parts: [{ text: 'Et la mer ?' }] }))
  expect(field).toHaveValue('')
  expect(sent('send')).toHaveLength(0)
})

it('makes a thread of the first message, and follows its run at its own address', async () => {
  const sent = serve({ running: true, state: { messages: [asked] } }, { at: '/new?vitesse=4' })
  await userEvent.type(await screen.findByPlaceholderText('Poser une question'), 'Que montre le phare ?{Enter}')
  expect(await screen.findByText('en cours')).toBeInTheDocument()
  expect(here()).toBe('/c/7?vitesse=4')
  expect(sent('chat')).toHaveLength(1)
  expect(sent('chat')[0].body).toMatchObject({ speed: 4, commands: [{ message: { parts: [{ text: 'Que montre le phare ?' }] } }] })
  expect(sent('resume')).toHaveLength(1)
})

const text = inquiry().trace.answer!.parts.map((p) => p.text).join('\n\n')
const ended = (status: 'complete' | 'interrupted'): ThreadState => ({
  messages: [asked, { id: 'a1', role: 'assistant', status, trace_id: 't-20260101-00000001', parts: [reflection(null), { type: 'text', text }] }],
})

it('opens the path of a passage, then the tree, once the inquiry is finished', async () => {
  serve({ state: ended('complete') }, { at: '/c/7?vitesse=4' })
  // The text is drawn again once the trace is there
  await screen.findByRole('button', { name: 'Voir l’arbre des questions' })
  await userEvent.click(screen.getByRole('button', { name: 'Lumières, 1900, p.\u00a03, §\u00a01' }))
  const panel = () => screen.getByRole('dialog')
  expect(panel()).toHaveAccessibleName('Lumières, 1900, p.\u00a03, §\u00a01')
  expect(here()).toContain('vitesse=4&enquete=')
  await userEvent.click(within(panel()).getByRole('button', { name: 'Voir la question dans l’arbre' }))
  expect(panel()).toHaveAccessibleName('L’arbre des questions')
  expect(within(panel()).getByRole('status')).toHaveTextContent('Branche de la question choisie')
  await userEvent.click(within(panel()).getByRole('button', { name: 'Retour' }))
  await waitFor(() => expect(panel()).toHaveAccessibleName(/^Lumières/))
  await userEvent.keyboard('{Escape}')
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(here()).toBe('/c/7?vitesse=4')
})

it('opens the text alone of a passage of an interrupted inquiry, and says what happened', async () => {
  serve({ state: ended('interrupted') })
  expect(await screen.findByText(/interrompue par un redémarrage du serveur/)).toBeInTheDocument()
  expect(screen.getAllByText('Lumières').length).toBeGreaterThan(0)
  await userEvent.click(screen.getAllByRole('button', { name: /Lumières/ })[0])
  const panel = screen.getByRole('dialog', { name: /Lumières/ })
  expect((await within(panel).findByText('éclaire la mer')).tagName).toBe('MARK')
  expect(here()).not.toContain('enquete=')
  await userEvent.click(within(panel).getByRole('button', { name: 'Fermer' }))
  expect(screen.queryByText(/arbre des questions/)).not.toBeInTheDocument()
})

it('says so when the trace cannot be read', async () => {
  serve({ state: ended('complete') }, { trace: null })
  expect(await screen.findByText(/ses références ouvrent le texte/)).toBeInTheDocument()
  await userEvent.click(screen.getAllByRole('button', { name: /Lumières/ })[0])
  expect(await within(await screen.findByRole('dialog')).findByText('éclaire la mer')).toBeInTheDocument()
})

it('keeps what the agent said before its search', async () => {
  serve({ state: agent('complete', {}, { type: 'data', name: 'said', data: { text: 'Je fouille le port.' } }, reflection({ interrupted: true }), { type: 'text', text: 'Rien au port.' }) })
  const said = await screen.findByText('Je fouille le port.')
  expect(said.compareDocumentPosition(screen.getByText('Rien au port.'))).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
})

const CLAUDE: Engine = { engine: 'claude', model: 'claude-opus-5-6', problem: null }
const agent = (status: 'running' | 'complete' | 'stopped' | 'failed', run: Partial<AgentRun>, ...parts: ThreadState['messages'][number]['parts']): ThreadState => ({
  messages: [asked, { id: 'a1', role: 'assistant', status, trace_id: 't-20260101-00000001', parts: [{ type: 'data', name: 'run', data: { engine: 'claude', model: 'claude-opus-5-6', ...run } }, ...parts] }],
})
const cut = (run: Partial<AgentRun>) => agent('stopped', { session: 's', unfinished: true, seconds: 64, cost: 0.4, ...run }, reflection({ interrupted: true }))

it('says when nothing can answer', async () => {
  serve({}, { at: '/new', engine: { engine: null, model: null, problem: 'no_engine' } })
  expect(await screen.findByText(/Vos conversations restent lisibles/)).toBeInTheDocument()
  expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
})

it('names what answers, and what keeps it from starting', async () => {
  serve({}, { at: '/new', engine: { ...CLAUDE, problem: 'mcp_down' }, refuses: 'mcp_down' })
  expect(await screen.findByText('Claude Code, Opus 5.6')).toBeInTheDocument()
  expect(screen.getByRole('alert')).toHaveTextContent(/make mcp/)
  await userEvent.type(screen.getByPlaceholderText('Poser une question'), 'Et la mer ?{Enter}')
  await waitFor(() => expect(screen.getAllByRole('alert')).toHaveLength(2))
  expect(screen.getByPlaceholderText('Poser une question')).toHaveValue('Et la mer ?')
})

it('gives back a message the server refuses', async () => {
  serve({ state: ended('complete') }, { engine: CLAUDE, refuses: 'busy' })
  await userEvent.type(await screen.findByPlaceholderText('Poser une question'), 'Et la mer ?{Enter}')
  expect(await screen.findByText(/déjà en cours dans une autre conversation/)).toBeInTheDocument()
  expect(screen.getByPlaceholderText('Poser une question')).toHaveValue('Et la mer ?')
})

it('asks whether to take up a stopped inquiry, and sends yes as a message', async () => {
  const sent = serve({ state: cut({}) }, { engine: CLAUDE })
  const group = await screen.findByRole('group', { name: /Voulez-vous que je reprenne l’enquête/ })
  expect(screen.getByText('Claude Code, Opus 5.6 · 1 min 4 s · coût estimé 0,40 $')).toBeInTheDocument()
  await userEvent.click(within(group).getByRole('button', { name: 'Oui' }))
  await waitFor(() => expect(sent('send')).toHaveLength(1))
  expect(sent('send')[0].body).toMatchObject({ commands: [{ message: { parts: [{ text: /^Oui, reprends/ }] } }] })
  expect(screen.queryByRole('group', { name: /reprenne/ })).not.toBeInTheDocument()
})

it('keeps a no without calling the agent, and still takes a message', async () => {
  const sent = serve({ state: cut({}) }, { engine: CLAUDE })
  await userEvent.click(await screen.findByRole('button', { name: 'Non' }))
  expect(await screen.findByText('Vous avez choisi de ne pas la reprendre.')).toBeInTheDocument()
  expect(screen.queryByRole('group', { name: /reprenne/ })).not.toBeInTheDocument()
  expect(sent('send')).toHaveLength(0)
  expect(screen.getByPlaceholderText('Poser une question')).toBeInTheDocument()
})

it('asks nothing when the agent has nothing to take up, and says what went wrong', async () => {
  serve({ state: agent('failed', { problem: 'signed_out', unfinished: true }) }, { engine: CLAUDE })
  expect(await screen.findByText(/n’est pas connecté/)).toBeInTheDocument()
  expect(screen.queryByRole('group', { name: /reprenne/ })).not.toBeInTheDocument()
})

it('marks what is still being written, and a remark the agent has not read', async () => {
  const waiting = [{ id: 'u2', parts: [{ type: 'text' as const, text: 'Et la mer ?' }] }]
  serve({ state: agent('failed', { problem: 'budget', draft: true, waiting }, reflection(null), { type: 'text', text: 'Le phare mon' }) }, { engine: CLAUDE })
  expect(await screen.findByText('provisoire')).toBeInTheDocument()
  expect(screen.getByText('Et la mer ?')).toBeInTheDocument()
  expect(screen.getByText('L’agent n’a pas lu cette remarque.')).toBeInTheDocument()
  expect(screen.getByText(/budget prévu/)).toBeInTheDocument()
})

it('shows a plain reply as it was said, its passages open', async () => {
  const text = 'Je veux dire que la mer luit [fable_1900_LUM_s1_p1].'
  serve({ state: agent('complete', { unfinished: false }, { type: 'text', text }) }, { engine: CLAUDE })
  expect(await screen.findByText(/Je veux dire que la mer luit/)).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /arbre des questions/ })).not.toBeInTheDocument()
})

it('shows the whole answer when the page kept with the inquiry is only its beginning', async () => {
  const whole = 'La réponse entière, dite après la page.'
  serve({ state: agent('complete', { answered: true, partial_page: true }, reflection(null), { type: 'text', text: whole }) }, { engine: CLAUDE })
  expect(await screen.findByText(whole)).toBeInTheDocument()
  expect(screen.getByText(/n’a enregistré que le début/)).toBeInTheDocument()
  expect(await screen.findByRole('button', { name: /arbre des questions/ })).toBeInTheDocument()
})

it('names in a reply the passages met in the inquiry above it', async () => {
  const [id, met] = Object.entries(inquiry().passages)[0]
  const above = agent('complete', { answered: true }, reflection(null), { type: 'text', text })
  const reply = agent('running', {}, { type: 'text', text: `Voir [${id}].` }).messages[1]
  serve({ state: { messages: [...above.messages, { ...asked, id: 'u2' }, { ...reply, id: 'a2', trace_id: null }] } }, { engine: CLAUDE })
  const said = (await screen.findByText(/^Voir/)).closest('p')!
  expect(said).toHaveTextContent(met.work_title)
  expect(said).not.toHaveTextContent(id)
})
