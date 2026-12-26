import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from '../api/client'
import { LIGHT, inquiry } from '../inquiry/fixture'
import { Inquiries } from './Inquiries'
import { InquiryPage } from './InquiryPage'

vi.mock('../api/client', async (original) => ({
  ...(await original<typeof import('../api/client')>()),
  api: { listTraces: vi.fn(), getTrace: vi.fn(), getTracePassage: vi.fn(), analyseTerm: vi.fn() },
}))

function open(path: string) {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/enquetes" element={<Inquiries />} />
          <Route path="/enquetes/:traceId" element={<InquiryPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}
const AT = '/enquetes/t-20260101-00000001'
afterEach(() => vi.clearAllMocks())

describe('inquiries', () => {
  it('lists them, the unfinished ones folded', async () => {
    const heading = { question: 'Que montre le phare ?', created: '2026-01-01T10:00:00+00:00', agent: null, format: 2, questions: 4, calls: 1 }
    vi.mocked(api.listTraces).mockResolvedValue({
      traces: [
        { ...heading, trace_id: 'a', state: 'closed' },
        { ...heading, trace_id: 'b', state: 'unfinished' },
      ],
    })
    open('/enquetes')
    expect((await screen.findAllByRole('link'))[0]).toHaveAttribute('href', '/enquetes/a')
    expect(screen.getByText(/page finale non enregistrée/)).toBeInTheDocument()
    expect(screen.getByText('Une enquête inachevée').closest('details')).not.toHaveAttribute('open')
  })

  it('opens a passage, then a term, comes back, and closes', async () => {
    vi.mocked(api.getTrace).mockResolvedValue(inquiry())
    open(AT)
    await userEvent.click(await screen.findByRole('button', { name: 'Lumières, 1900, p.\u00a03, §\u00a01' }))
    const panel = () => screen.getByRole('dialog')
    expect(panel()).toHaveAccessibleName('Lumières, 1900, p.\u00a03, §\u00a01')
    expect(screen.getByRole('status')).toHaveTextContent('Branche du passage choisi')
    await userEvent.click(within(panel()).getAllByRole('button', { name: 'phare' })[0])
    expect(panel()).toHaveAccessibleName('Autour de « phare »')
    await userEvent.click(within(panel()).getByRole('button', { name: 'Retour' }))
    await waitFor(() => expect(panel()).toHaveAccessibleName('Lumières, 1900, p.\u00a03, §\u00a01'))
    await userEvent.keyboard('{Escape}')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('goes from the window of a term to its questions in the tree', async () => {
    vi.mocked(api.getTrace).mockResolvedValue(inquiry())
    open(`${AT}?terme=phare`)
    await userEvent.click(await screen.findByRole('button', { name: /Les voir dans l’arbre/ }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Questions qui reprennent « phare » ou ce qui fut rendu pour lui')
  })

  it('fetches the text of a passage only when it is read', async () => {
    vi.mocked(api.getTrace).mockResolvedValue(inquiry())
    vi.mocked(api.getTracePassage).mockResolvedValue({ passage_id: LIGHT, text: 'Il éclaire la mer.', marks: [] })
    open(`${AT}?passage=${LIGHT}`)
    const details = (await screen.findByText('Lire le passage')).closest('details')!
    expect(api.getTracePassage).not.toHaveBeenCalled()
    details.open = true
    details.dispatchEvent(new Event('toggle'))
    expect(await screen.findByText('Il éclaire la mer.')).toBeInTheDocument()
  })

  it('says when the inquiry does not exist, or when the passages are out of reach', async () => {
    vi.mocked(api.getTrace).mockRejectedValueOnce(new ApiError(404, 'no'))
    open(AT)
    expect(await screen.findByRole('alert')).toHaveTextContent('n’existe pas')
    vi.mocked(api.getTrace).mockResolvedValue({ ...inquiry(), passages_available: false })
    open(AT)
    expect(await screen.findByText(/index des passages ne répond pas/)).toBeInTheDocument()
  })

  it('opens a term from the title, and computes an analysis only when asked', async () => {
    vi.mocked(api.getTrace).mockResolvedValue(inquiry())
    vi.mocked(api.analyseTerm).mockResolvedValue({
      tool: 'lexical_field', arguments: { terms: ['phare'] }, result: { neighbours: [{ word: 'fanal', similarity: 0.7 }] },
    })
    open(AT)
    const title = await screen.findByRole('heading', { level: 1 })
    await userEvent.click(within(title).getByRole('button', { name: 'phare' }))
    await userEvent.click(screen.getByRole('tab', { name: 'Mots voisins' }))
    expect(api.analyseTerm).not.toHaveBeenCalled()
    await userEvent.click(screen.getByRole('button', { name: 'Calculer maintenant' }))
    expect(await screen.findByText('fanal')).toBeInTheDocument()
    expect(api.analyseTerm).toHaveBeenCalledExactlyOnceWith('neighbours', 'phare')
  })
})
