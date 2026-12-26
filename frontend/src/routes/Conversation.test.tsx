import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { Conversation } from './Conversation'
import { TurnUiProvider } from '../state/turnUi'

function chunk(id: string) {
  return {
    chunk_id: id,
    work_id: 'W',
    section_path: '',
    paragraph_ids: [],
    page_start: { number: null, display: '' },
    page_end: { number: null, display: '' },
    text: `Texte ${id}`,
    score: 0.5,
  }
}

const CHUNKS = ['c1', 'c2', 'c3', 'c4', 'c5'].map(chunk)

// Regression test for a bug where the freshly-created turn's <TurnCard>
// (holding client-only chunk include/exclude state, state/turnUi.tsx) got
// swapped for a second, separately-hydrated <TurnCard> instance as soon as
// the conversation's turns list caught up (see the comment above
// `draftTurnIds` in Conversation.tsx) — a chunk excluded right around that
// swap could land on the about-to-be-discarded instance and silently be
// lost. The redirect that triggers this swap fires right after retrieval,
// so the exclusions below race it; the persisted included set
// (POST /turns/{id}/included-chunks) must still end up with only c1.
describe('Conversation — draft turn stays on one controller instance', () => {
  let includedBodies: Array<{ chunk_ids: string[] }> = []

  beforeEach(() => {
    includedBodies = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init?: RequestInit) => {
        const ok = (body: unknown) => Promise.resolve({ ok: true, status: 200, json: async () => body })
        if (url.endsWith('/retrieve')) return ok({ turn_id: 1, conversation_id: 1, chunks: CHUNKS })
        if (url.endsWith('/confidence-preview')) {
          return ok({ retrieval_confidence_tier: 'moyenne' })
        }
        if (url.endsWith('/included-chunks')) {
          const body = JSON.parse(init!.body as string)
          includedBodies.push(body)
          return ok(body)
        }
        if (url.endsWith('/neighbor-chunks')) return ok({ chunk_ids: [] })
        if (url.includes('/conversations/1') && !url.includes('/turns')) {
          return ok({ conversation_id: 1, turns: [{ turn_id: 1, query: 'Q', created_at: 'now' }] })
        }
        if (url.endsWith('/turns/1')) {
          return ok({
            turn_id: 1,
            conversation_id: 1,
            query: 'Q',
            created_at: 'now',
            retrieved_chunks: CHUNKS.map((c, i) => ({ ...c, rank: i })),
          })
        }
        throw new Error(`Unhandled fetch: ${url}`)
      }),
    )
  })

  it('keeps chunk exclusions made right after retrieval once the turns list catches up', async () => {
    const user = userEvent.setup()
    const client = new QueryClient()
    render(
      <QueryClientProvider client={client}>
        <TurnUiProvider>
          <MemoryRouter initialEntries={['/recherche']}>
            <Routes>
              <Route path="/recherche" element={<Conversation />} />
              <Route path="/recherche/nouvelle/:draftId" element={<Conversation />} />
              <Route path="/recherche/:conversationId" element={<Conversation />} />
            </Routes>
          </MemoryRouter>
        </TurnUiProvider>
      </QueryClientProvider>,
    )

    const input = await screen.findByPlaceholderText(/./)
    await user.type(input, 'Ma question{Enter}')

    // No settle wait: exclude immediately, the way an impatient real user
    // would, racing the conversation-list refetch this component triggers
    // right after retrieval creates the turn.
    //
    // Only the top 3 (c1-c3) start included (docs/legacy/ROADMAP.md, Sprint 12) —
    // c4/c5 are already excluded by default, so only c2/c3 need an explicit
    // click to land on "only c1 included".
    const c2Card = await screen.findByTestId('chunk-card-c2')
    const c3Card = screen.getByTestId('chunk-card-c3')
    await user.click(within(c2Card).getByText('Exclure'))
    await user.click(within(c3Card).getByText('Exclure'))

    await waitFor(() => expect(includedBodies.at(-1)?.chunk_ids).toEqual(['c1']))
  })
})

const NOTE_TEXT = 'Chaque question est indépendante — pas de mémoire des échanges précédents.'

// Sprint 8 addendum: no cross-turn context — the transparency note must
// only appear once a prior turn already exists in the conversation, not on
// an empty one where it wouldn't yet be relevant.
describe('Conversation — no-cross-turn-context transparency note', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        const ok = (body: unknown) => Promise.resolve({ ok: true, status: 200, json: async () => body })
        if (url.endsWith('/conversations/1')) {
          return ok({ conversation_id: 1, turns: [{ turn_id: 1, query: 'Q', created_at: 'now' }] })
        }
        if (url.endsWith('/turns/1')) {
          return ok({
            turn_id: 1,
            conversation_id: 1,
            query: 'Q',
            created_at: 'now',
            retrieved_chunks: [],
          })
        }
        throw new Error(`Unhandled fetch: ${url}`)
      }),
    )
  })

  it('is absent on a brand-new, empty conversation', async () => {
    const client = new QueryClient()
    render(
      <QueryClientProvider client={client}>
        <TurnUiProvider>
          <MemoryRouter initialEntries={['/recherche']}>
            <Routes>
              <Route path="/recherche" element={<Conversation />} />
            </Routes>
          </MemoryRouter>
        </TurnUiProvider>
      </QueryClientProvider>,
    )

    await screen.findByPlaceholderText(/./)
    expect(screen.queryByText(NOTE_TEXT)).not.toBeInTheDocument()
  })

  it('appears near the input once a first turn already exists', async () => {
    const client = new QueryClient()
    render(
      <QueryClientProvider client={client}>
        <TurnUiProvider>
          <MemoryRouter initialEntries={['/recherche/1']}>
            <Routes>
              <Route path="/recherche/:conversationId" element={<Conversation />} />
            </Routes>
          </MemoryRouter>
        </TurnUiProvider>
      </QueryClientProvider>,
    )

    await waitFor(() => expect(screen.getByText(NOTE_TEXT)).toBeInTheDocument())
  })
})
