import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeAll, expect, it, vi } from 'vitest'
import type { Outcome } from '../components/Reflection'
import { question } from '../components/reflectionFixture'
import { ChatTrial, type ThreadState } from './ChatTrial'

beforeAll(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  Element.prototype.scrollTo = () => {}
})
afterEach(() => vi.restoreAllMocks())

const asked: ThreadState['messages'][number] = { id: 'u1', role: 'user', parts: [{ type: 'text', text: 'Que montre le phare ?' }] }
const reflection = (outcome: Outcome | null): ThreadState['messages'][number]['parts'][number] => ({
  type: 'data', name: 'reflection', data: { types: [2], questions: [question({ steps: [{ tool: 'search', about: 'phare', works: [], outcome }] })], aside: [], saying: null },
})
const running: ThreadState = { messages: [asked, { id: 'a1', role: 'assistant', status: 'running', parts: [reflection(null)] }] }
const stopped: ThreadState = { messages: [asked, { id: 'a1', role: 'assistant', status: 'stopped', parts: [reflection({ interrupted: true })] }] }

/** An API whose stream stays open after the state it is given. */
function serve(thread: { running: boolean; state: ThreadState }) {
  const calls: { path: string; body: unknown }[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, init) => {
    const path = String(url).split('/').pop()!
    calls.push({ path, body: init?.body ? JSON.parse(String(init.body)) : undefined })
    if (path === 'fil') return Response.json(thread)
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
      <MemoryRouter initialEntries={['/essai-chat/fil']}>
        <Routes>
          <Route path="/essai-chat/:threadId" element={<ChatTrial />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return (path: string) => calls.filter((c) => c.path === path)
}

it('shows the steps as they come, and stops the run on the server', async () => {
  const sent = serve({ running: false, state: { messages: [] } })
  await userEvent.type(await screen.findByPlaceholderText('Poser une question'), 'Que montre le phare ?{Enter}')
  expect(await screen.findByText('en cours')).toBeInTheDocument()
  expect(sent('send')[0].body).toMatchObject({ commands: [{ type: 'add-message', message: { role: 'user' } }] })
  await userEvent.click(screen.getByRole('button', { name: 'Arrêter' }))
  expect(await screen.findByText('Enquête arrêtée.')).toBeInTheDocument()
  expect(screen.getByText('interrompu')).toBeInTheDocument()
  expect(sent('stop')).toHaveLength(1)
})

it('follows a run found in progress, and sends a remark without waiting for its end', async () => {
  const sent = serve({ running: true, state: { messages: [] } })
  const field = await screen.findByPlaceholderText('Ajouter une remarque')
  await waitFor(() => expect(sent('resume')).toHaveLength(1))
  await userEvent.type(field, 'Et la mer ?{Enter}')
  await waitFor(() => expect(sent('remarks')[0].body).toMatchObject({ parts: [{ text: 'Et la mer ?' }] }))
  expect(field).toHaveValue('')
  expect(sent('send')).toHaveLength(0)
})
