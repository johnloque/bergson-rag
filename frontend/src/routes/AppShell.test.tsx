import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, expect, it, vi } from 'vitest'
import { AppShell } from './AppShell'

afterEach(() => vi.restoreAllMocks())

it('opens the sidebar as a drawer, and closes it with Escape or by going to a page', async () => {
  const conversations = [
    { conversation_id: 2, created_at: 'now', title: null, first_query: 'Que montre le phare ?', kind: 'chat' },
    { conversation_id: 1, created_at: 'now', title: null, first_query: 'phare', kind: 'search' },
  ]
  vi.spyOn(globalThis, 'fetch').mockImplementation(async () => Response.json({ conversations }))
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={['/new']}>
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/new" element={<p>Nouveau fil</p>} />
            <Route path="/c/2" element={<p>Le fil</p>} />
            <Route path="/recherche/1" element={<p>La recherche</p>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
  const menu = screen.getByRole('button', { name: 'Menu' })
  await userEvent.click(menu)
  expect(menu).toHaveAttribute('aria-expanded', 'true')
  await userEvent.keyboard('{Escape}')
  expect(menu).toHaveAttribute('aria-expanded', 'false')
  expect(menu).toHaveFocus()

  await userEvent.click(menu)
  const [threads, searches] = screen.getAllByRole('navigation')
  await userEvent.click(await within(threads).findByText('Que montre le phare ?'))
  expect(screen.getByText('Le fil')).toBeInTheDocument()
  expect(menu).toHaveAttribute('aria-expanded', 'false')
  await userEvent.click(within(searches).getByText('phare'))
  expect(screen.getByText('La recherche')).toBeInTheDocument()
})
