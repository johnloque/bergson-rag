import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { Sidebar } from './Sidebar'

function jsonResponse(body: unknown) {
  return Promise.resolve({ ok: true, status: 200, json: async () => body })
}

function renderSidebar(extraRoutes: ReactNode = null) {
  const client = new QueryClient()
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/new']}>
        <Routes>
          <Route path="/new" element={<Sidebar />} />
          {extraRoutes}
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('Sidebar', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse({ conversations: [] })))
  })

  it('clicking the wordmark opens the guide, never the landing page', async () => {
    const user = userEvent.setup()
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemoryRouter initialEntries={['/new']}>
          <Routes>
            <Route path="/new" element={<Sidebar />} />
            <Route path="/guide" element={<div>Le guide</div>} />
            <Route path="/" element={<div>Écran d'accueil</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    )

    await user.click(screen.getByLabelText('Guide de Bergson-RAG'))
    expect(await screen.findByText('Le guide')).toBeInTheDocument()
    expect(screen.queryByText("Écran d'accueil")).not.toBeInTheDocument()
  })

  it('resizes via the drag handle and persists the width across a reload', async () => {
    const { unmount } = renderSidebar()
    const handle = screen.getByTestId('sidebar-resize-handle')

    fireEvent.mouseDown(handle)
    fireEvent.mouseMove(window, { clientX: 300 })
    fireEvent.mouseUp(window)

    expect(localStorage.getItem('bergson_sidebar_width')).toBe('300')
    unmount()

    // Reload: a fresh mount reads the persisted width back.
    renderSidebar()
    const aside = screen.getByTestId('sidebar-resize-handle').parentElement as HTMLElement
    expect(aside.style.width).toBe('300px')
  })

  it('leads to the guide, to the sources, to a new conversation and to the figures of use, and nowhere else', () => {
    renderSidebar()
    const buttons = screen.getAllByRole('button').map((b) => b.textContent || b.getAttribute('aria-label'))
    expect(buttons.slice(1)).toEqual(['Nouvelle conversation', 'Guide', 'Sources', 'Suivi de l’utilisation'])
  })

  it('conversation list behavior is unchanged: navigates to a conversation on click', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        jsonResponse({
          conversations: [{ conversation_id: 3, created_at: 'now', title: 'Une conversation', first_query: 'Q' }],
        }),
      ),
    )
    const user = userEvent.setup()
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemoryRouter initialEntries={['/new']}>
          <Routes>
            <Route path="/new" element={<Sidebar />} />
            <Route path="/c/:conversationId" element={<div>Conversation ouverte</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    )

    await user.click(await screen.findByText('Une conversation'))
    expect(await screen.findByText('Conversation ouverte')).toBeInTheDocument()
  })
})
