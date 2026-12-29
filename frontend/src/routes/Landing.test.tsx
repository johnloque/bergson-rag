import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { Landing } from './Landing'

describe('Landing', () => {
  beforeEach(() => {
    sessionStorage.clear()
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ conversations: [] }) })),
    )
  })

  it('shows once per session and is skipped on a second render in the same session', async () => {
    const { unmount } = render(
      <MemoryRouter>
        <Landing />
      </MemoryRouter>,
    )
    expect(await screen.findByText('Commencer')).toBeInTheDocument()
    unmount()

    render(
      <MemoryRouter>
        <Landing />
      </MemoryRouter>,
    )
    expect(screen.queryByText('Commencer')).not.toBeInTheDocument()
  })

  it('"Commencer" opens a new conversation, with the guide one click away', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/new" element={<div>Nouveau fil</div>} />
        </Routes>
      </MemoryRouter>,
    )

    expect(await screen.findByRole('link', { name: 'Lire le guide' })).toHaveAttribute('href', '/guide')
    await user.click(await screen.findByText('Commencer'))
    expect(await screen.findByText('Nouveau fil')).toBeInTheDocument()
  })

  describe('with animations', () => {
    const home = () =>
      render(
        <MemoryRouter initialEntries={['/']}>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/guide" element={<div>Le guide</div>} />
          </Routes>
        </MemoryRouter>,
      )
    beforeEach(() => vi.stubGlobal('matchMedia', () => ({ matches: false })))
    afterEach(() => vi.unstubAllGlobals())

    it('plays the quake, opens the page under the torn one, then clears it away', async () => {
      home()
      await userEvent.click(await screen.findByRole('link', { name: 'Lire le guide' }))
      expect(screen.queryByText('Le guide')).not.toBeInTheDocument()
      expect(await screen.findByText('Le guide', {}, { timeout: 2500 })).toBeInTheDocument()
      expect(document.querySelector('.home-tear')).toBeInTheDocument()
      await waitFor(() => expect(document.querySelector('.home-tear')).toBeNull(), { timeout: 2500 })
    })

    it('does not make a second click wait', async () => {
      home()
      const link = await screen.findByRole('link', { name: 'Lire le guide' })
      await userEvent.click(link)
      await userEvent.click(link)
      expect(screen.getByText('Le guide')).toBeInTheDocument()
      expect(document.querySelector('.home-tear')).toBeNull()
    })
  })
})
