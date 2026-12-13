import { describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import { TurnCard } from './TurnCard'
import { TurnUiProvider } from '../state/turnUi'

const CHUNK_A = {
  chunk_id: 'W_c1',
  work_id: 'W',
  section_path: '',
  paragraph_ids: [],
  page_start: { number: null, display: '' },
  page_end: { number: null, display: '' },
  text: 'Texte du chunk A',
  score: 0.5,
}
const CHUNK_B = { ...CHUNK_A, chunk_id: 'W_c2', text: 'Texte du chunk B' }

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve({ ok: true, status, json: async () => body })
}

function renderTurnCard(props: Parameters<typeof TurnCard>[0]) {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <TurnUiProvider>
        <MemoryRouter>
          <TurnCard {...props} />
        </MemoryRouter>
      </TurnUiProvider>
    </QueryClientProvider>,
  )
}

describe('TurnCard integration', () => {
  it('shows the chunk rail once retrieval resolves, with no generation step', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.endsWith('/retrieve')) {
          return jsonResponse({ turn_id: 1, conversation_id: 1, chunks: [CHUNK_A, CHUNK_B] })
        }
        if (url.endsWith('/confidence-preview')) {
          return jsonResponse({ retrieval_confidence_tier: 'moyenne' })
        }
        if (url.endsWith('/included-chunks') || url.endsWith('/neighbor-chunks')) {
          return jsonResponse({ chunk_ids: [] })
        }
        throw new Error(`Unhandled fetch: ${url}`)
      }),
    )

    renderTurnCard({ pendingQuery: 'Quelle est la nature du temps ?' })

    await screen.findByTestId('chunk-rail')
    expect(screen.getByText('Texte du chunk A')).toBeInTheDocument()
    expect(screen.queryByText('Générer')).not.toBeInTheDocument()
  })
})

// A manually-included neighbor chunk is persisted (POST
// /turns/{id}/neighbor-chunks) and comes back resolved in GET /turns/{id}'s
// neighbor_chunks, so a hard refresh keeps it in the rail with its real
// citation instead of losing it.
describe('TurnCard — neighbor-origin chunk survives a reload', () => {
  const NEIGHBOR = {
    chunk_id: 'bergson_1907_EC_s1_c6',
    work_id: '1907_EC',
    section_id: 'bergson_1907_EC_s1',
    section_path: '',
    paragraph_ids: ['bergson_1907_EC_s1_p6'],
    page_start: { number: null, display: '' },
    page_end: { number: null, display: '' },
    text: 'Un passage voisin.',
  }

  it('renders the neighbor chunk with its real citation after a fresh mount', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.endsWith('/turns/1')) {
          return jsonResponse({
            turn_id: 1,
            conversation_id: 1,
            query: 'Quelle est la nature du temps ?',
            created_at: new Date().toISOString(),
            retrieved_chunks: [{ ...CHUNK_A, rank: 0 }],
            included_chunk_ids: null,
            neighbor_chunks: [NEIGHBOR],
          })
        }
        if (url.endsWith('/confidence-preview')) {
          return jsonResponse({ retrieval_confidence_tier: 'moyenne' })
        }
        if (url.endsWith('/included-chunks') || url.endsWith('/neighbor-chunks')) {
          return jsonResponse({ chunk_ids: [] })
        }
        throw new Error(`Unhandled fetch: ${url}`)
      }),
    )

    renderTurnCard({ turnId: 1, conversationId: 1 })

    const rail = await screen.findByTestId('neighbor-rail')
    const card = within(rail).getByTestId(`chunk-card-${NEIGHBOR.chunk_id}`)
    expect(within(card).getByTestId('chunk-citation').textContent).toContain('1907')
  })
})

// Regression test: persistence.create_turn (src/api/persistence.py) commits
// a turn well before its /retrieve call finishes hybrid search + reranking
// and saves retrieved_chunks (src/api/main.py) — so GET /turns/{id} can
// legitimately come back with an empty retrieved_chunks list for a turn
// whose retrieval simply hasn't finished yet (a hard refresh landing mid-
// retrieval). The hydrate effect used to report that as `retrieveState:
// 'done'` unconditionally — a checkmark and an empty chunk rail, as if
// retrieval had genuinely found nothing. It now polls instead.
describe('TurnCard — hydrating a turn whose retrieval has not finished yet', () => {
  it('keeps the spinner and polls instead of showing a false "done" with an empty chunk rail', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    let turnsCallCount = 0

    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.endsWith('/turns/1')) {
          turnsCallCount += 1
          return jsonResponse({
            turn_id: 1,
            conversation_id: 1,
            query: 'Quelle est la nature du temps ?',
            created_at: new Date().toISOString(),
            // Empty on the first two calls -- retrieval hasn't saved its
            // chunks yet -- then populated from the third call onward.
            retrieved_chunks: turnsCallCount < 3 ? [] : [{ ...CHUNK_A, rank: 0 }],
          })
        }
        if (url.endsWith('/confidence-preview')) {
          return jsonResponse({ retrieval_confidence_tier: 'moyenne' })
        }
        throw new Error(`Unhandled fetch: ${url}`)
      }),
    )

    try {
      renderTurnCard({ turnId: 1, conversationId: 1 })

      await vi.waitFor(() => expect(screen.getByText('Recherche des passages pertinents')).toBeInTheDocument())
      expect(turnsCallCount).toBe(1)
      expect(screen.queryByTestId('chunk-rail')).not.toBeInTheDocument()

      await vi.advanceTimersByTimeAsync(2000)
      await vi.waitFor(() => expect(turnsCallCount).toBe(2))
      expect(screen.queryByTestId('chunk-rail')).not.toBeInTheDocument()

      await vi.advanceTimersByTimeAsync(2000)
      await vi.waitFor(() => expect(screen.getByTestId('chunk-rail')).toBeInTheDocument())
      expect(turnsCallCount).toBe(3)
      expect(screen.getByText('Texte du chunk A')).toBeInTheDocument()
    } finally {
      vi.useRealTimers()
    }
  })
})
