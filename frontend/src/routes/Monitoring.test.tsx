import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { AnswerUse, CommentState, Monitoring } from '../api/types'
import { AppRoutes } from '../App'
import { INQUIRY } from '../inquiry/model'
import { WORKS } from '../lib/works'

afterEach(() => vi.restoreAllMocks())

const PASSAGES = [172, 286, 216, 436, 230, 276, 237, 311]
const works = (use: Partial<Record<'read' | 'opened' | 'cited', number[]>> = {}): Monitoring['works'] =>
  WORKS.map((w, i) => ({
    work_id: w.id, title: w.title, year: w.year, passages: PASSAGES[i],
    read: use.read?.[i] ?? 0, opened: use.opened?.[i] ?? 0, cited: use.cited?.[i] ?? 0,
  }))
const EMPTY: Monitoring = {
  today: '2026-03-10', first_day: null, activity: [], inquiries: 0, inquiries_with_citations: 0, unreadable_traces: 0,
  works: works(), tools: [],
  trees: { shapes: [], types: {}, untyped: 0, counter_checks: 0, trees_with_counter_check: 0, starts: {}, starts_unrecorded: 0, verdicts: {}, verdicts_unrecorded: 0 },
  answers: [], replays: 0,
  outcomes: { finished: 0, interrupted: 0, failed: 0, running: 0, unfinished: 0 },
}
const answer = (more: Partial<AnswerUse> = {}): AnswerUse => ({
  conversation_id: 3, at: '2026-03-09T10:00:00Z', inquiry: true, status: 'complete', problem: null, cost: 1.2, seconds: 130, ...more,
})
const FULL: Monitoring = {
  ...EMPTY, first_day: '2026-03-08',
  activity: [{ day: '2026-03-08', conversations: 1, messages: 2, inquiries: 0 }, { day: '2026-03-09', conversations: 1, messages: 1, inquiries: 3 }],
  inquiries: 12, inquiries_with_citations: 11,
  works: works({ read: [40, 40, 2, 50, 30, 60, 30, 40], opened: [1, 0, 0, 2, 0, 0, 0, 0], cited: [10, 10, 0, 12, 8, 20, 8, 10] }),
  tools: [{ tool: 'search', calls: 20, failed: 2, timed: 18, median_ms: 3200, p95_ms: null }, { tool: 'read_span', calls: 3, failed: 0, timed: 0, median_ms: null, p95_ms: null }, { tool: 'cooccurrence', calls: 40, failed: 0, timed: 40, median_ms: 11, p95_ms: 4100 }],
  trees: {
    shapes: [{ questions: 4, depth: 1 }, { questions: 6, depth: 2 }], types: { 2: 5, 5: 3 }, untyped: 0, counter_checks: 2, trees_with_counter_check: 1,
    starts: { passage: 4, conclusion: 1 }, starts_unrecorded: 5, verdicts: { confirmed: 3, refuted: 1 }, verdicts_unrecorded: 2,
  },
  answers: [answer(), answer({ inquiry: false, cost: null, status: 'stopped', seconds: 8 }), answer({ status: 'failed', problem: 'quota' })],
  outcomes: { finished: 2, interrupted: 0, failed: 0, running: 0, unfinished: 1 },
}

const SILENT: CommentState = { comment: null, problem: 'no_engine' }
function open(figures: Monitoring | ((url: string) => Response), comment: (asked: boolean) => Response = () => Response.json(SILENT)) {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, init) =>
    String(url).includes('/monitoring/comment') ? comment(init?.method === 'POST') :
    !String(url).includes('/monitoring') ? Response.json({ conversations: [] }) : typeof figures === 'function' ? figures(String(url)) : Response.json(figures),
  )
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retryDelay: 1 } } })}>
      <MemoryRouter initialEntries={['/suivi']}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}
/** The page once loaded, its spaces made plain. */
const text = async (heading: string) => {
  await screen.findByRole('heading', { name: heading })
  return document.querySelector('.suivi')!.textContent!.replace(/\s/g, ' ')
}

describe('the page of use', () => {
  it('invites to ask on a first installation, with the eight books', async () => {
    open(EMPTY)
    expect(await text('Les huit livres où il cherchera')).toContain('Rien encore.')
    expect(screen.getByRole('link', { name: 'Poser une première question' })).toHaveAttribute('href', '/new')
    expect(document.querySelectorAll('.pile-title')).toHaveLength(8)
    expect(screen.queryByText('Coût et durée des réponses')).not.toBeInTheDocument()
  })

  it('puts its sections in the order asked', async () => {
    open(FULL)
    await text('Complétion')
    expect([...document.querySelectorAll('.suivi h2')].map((h) => h.textContent)).toEqual([
      'Coût et durée des réponses', 'Volume d’usage', 'Représentation des ouvrages', 'Outils appelés', 'Arbres de questions', 'Complétion',
    ])
  })

  it('names the book left aside and the one most used, against their part of the corpus', async () => {
    open(FULL)
    const page = await text('Représentation des ouvrages')
    expect(page).toContain('Le plus en retrait est Le rire : aucun passage cité sur 78, alors qu’il fait 10 % du corpus.')
    expect(page).toContain('Le plus sollicité est Durée et simultanéité : 26 % des passages cités, pour 13 % du corpus.')
    expect(page).toContain('Les citations viennent de 11 enquêtes ; une autre, ancienne ou sans réponse finale, n’en a pas enregistré.')
  })

  it('sets the share of a book against its part, and its passages cited among those read', async () => {
    open(FULL)
    await text('Représentation des ouvrages')
    const book = screen.getByRole('img', { name: /Durée et simultanéité/ })
    expect(book.getAttribute('aria-label')!.replace(/\s/g, ' ')).toBe('60 passages lus, 1,6 fois sa part, dont 20 cités, 2,0 fois sa part, Durée et simultanéité, 21 % des passages lus, pour 13 % du corpus')
    // 21 % of the passages read, the largest share, and a line at 13 %
    expect(book.querySelector<HTMLElement>('.pile-shelf .pile-book')!.style.width).toBe('100%')
    expect(book.querySelector<HTMLElement>('.pile-due')!.style.left).toMatch(/^62\./)
    expect(book.querySelectorAll('.pile-units i').length).toBe(30) // two passages a square
    expect(book.querySelectorAll('.pile-units .pile-cited').length).toBe(10)
  })

  it('draws the comparison under ten inquiries, and concludes nothing from it', async () => {
    open({ ...FULL, inquiries: 9, inquiries_with_citations: 9 })
    const page = await text('Représentation des ouvrages')
    expect(page).toContain('Trop peu d’enquêtes sur cette période pour dire')
    expect(page).toContain('à partir de 10 enquêtes et de 50 passages lus')
    const book = screen.getByRole('img', { name: /Durée et simultanéité/ })
    expect(book).toHaveAccessibleName('60 passages lus, dont 20 cités, Durée et simultanéité, 21 % des passages lus, pour 13 % du corpus')
    expect(book.querySelector('.pile-shelf .pile-book')).toBeInTheDocument()
    expect(page).not.toContain('Le plus en retrait')
    expect([book.querySelectorAll('.pile-units i').length, book.querySelectorAll('.pile-units .pile-cited').length]).toEqual([30, 10])
  })

  it('says that citations were not recorded, and never shows them as zeros', async () => {
    open({ ...FULL, inquiries_with_citations: 0, works: works({ read: [9, 9, 9, 9, 9, 9, 9, 9] }) })
    expect(await text('Représentation des ouvrages')).toContain('Citations non enregistrées pour ces enquêtes.')
    expect(screen.queryByRole('img', { name: /cité/ })).not.toBeInTheDocument()
  })

  it('asks for the figures of a period, and keeps the way back when it is empty', async () => {
    const asked: string[] = []
    open((url) => {
      asked.push(url.split('/monitoring')[1])
      return Response.json(url.includes('since') ? { ...EMPTY, first_day: '2026-03-08' } : FULL)
    })
    await text('Volume d’usage')
    expect(screen.getByLabelText('du')).toHaveValue('2026-03-08')
    expect(screen.getByRole('button', { name: 'Depuis le début' })).toHaveAttribute('aria-pressed', 'true')
    await userEvent.click(screen.getByRole('button', { name: '7 derniers jours' }))
    expect(await screen.findByText(/Rien sur cette période/)).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('au'), { target: { value: '2026-03-09' } })
    await waitFor(() => expect(asked.at(-1)).toBe('?since=2026-03-04&until=2026-03-09'))
    await userEvent.click(screen.getByRole('button', { name: 'Depuis le début' }))
    expect(await screen.findByText('Volume d’usage')).toBeInTheDocument()
    expect(asked[0]).toBe('')
  })

  it('tells apart what was not recorded in the tools, the trees and the costs', async () => {
    open(FULL)
    const page = await text('Coût et durée des réponses')
    expect(screen.getByRole('row', { name: /Recherche/ })).toHaveTextContent(/20, dont 2 en échec3,2 strop peu d’appels/)
    expect(screen.getByRole('row', { name: /Lecture/ })).toHaveTextContent('non enregistrée')
    expect(screen.getByRole('row', { name: /Associations/ })).toHaveTextContent(/11 ms4,1 s/)
    expect(screen.getByRole('row', { name: /Emplois/ })).toHaveTextContent('jamais appelé')
    expect(page).toContain('Non enregistré pour 5 questions')
    expect(page).toContain('Verdict non enregistré pour 2 autres hypothèses.')
    expect(page).toContain('En tout, 2,40 $ pour 2 réponses, et 4 min 28 s de travail de l’agent.')
    expect(page).toContain('Non enregistré : le coût de 1 réponse')
    expect(page).toContain('1la limite d’utilisation du compte Claude était atteinte')
    expect(page).toContain('inachevées, raison non enregistrée')
    expect(page).not.toMatch(/undefined|NaN|Infinity|null/)
  })

  it('says what an inquiry is, in the words of the guide', async () => {
    open(FULL)
    await text('Volume d’usage')
    const said = INQUIRY.replace(/\s/g, ' ')
    expect(screen.getByText(said, { exact: false })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('link', { name: 'Voir un exemple dans le guide' }))
    expect(await screen.findByRole('heading', { name: 'Ce qu’est une enquête' })).toBeInTheDocument()
    expect(screen.getByText(said, { exact: false })).toBeInTheDocument()
  })

  it('leaves the trees out when no question was divided', async () => {
    open({ ...FULL, trees: EMPTY.trees })
    await text('Outils appelés')
    expect(screen.queryByText('Arbres de questions')).not.toBeInTheDocument()
  })

  it('is one stop of the Tab key per chart, then the arrows; Escape hides the words', async () => {
    const user = userEvent.setup()
    open(FULL)
    await text('Représentation des ouvrages')
    const pile = screen.getByRole('group', { name: /Passages de chaque livre/ })
    const marks = within(pile).getAllByRole('img')
    expect(marks.filter((m) => m.tabIndex === 0)).toEqual([marks[0]])
    marks[0].focus()
    await user.keyboard('{ArrowRight}')
    expect(marks[1]).toHaveFocus()
    expect(await screen.findByRole('tooltip')).toHaveTextContent('40 passages lus')
    await user.keyboard('{Escape}')
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument()
  })

  it('opens the conversation of an answer', async () => {
    open(FULL)
    await text('Coût et durée des réponses')
    expect(screen.getAllByRole('link', { name: /ouvrir la conversation/ })[0]).toHaveAttribute('href', '/c/3')
  })

  it('says that the figures cannot be read, and tries again', async () => {
    let up = false
    open(() => (up ? Response.json(FULL) : new Response('', { status: 500 })))
    expect(await screen.findByRole('alert')).toHaveTextContent('Les chiffres n’ont pas pu être lus.')
    up = true
    await userEvent.click(screen.getByRole('button', { name: 'Réessayer' }))
    expect(await screen.findByText('Volume d’usage')).toBeInTheDocument()
  })

  it('has Claude comment only when asked, and says who wrote what', async () => {
    const sections = { books: 'Le rire sert peu.', time: null, tools: 'La recherche domine.', trees: null, cost: null, endings: null }
    const asked: boolean[] = []
    open(FULL, (posted) => {
      asked.push(posted)
      return Response.json({ comment: posted ? { sections, at: '2026-03-10T10:00:00Z', model: 'claude-opus-5-6', cost: 0.04 } : null, problem: null })
    })
    const button = await screen.findByRole('button', { name: 'Commenter ces chiffres' })
    expect(asked).toEqual([false])
    await userEvent.click(button)
    expect(await screen.findByText('Le rire sert peu.')).toBeInTheDocument()
    expect(document.querySelectorAll('.said')).toHaveLength(2)
    expect(document.querySelector('.suivi')!.textContent!.replace(/\s/g, ' ')).toContain('sont de Claude (Opus 5.6)')
    expect(screen.queryByRole('button', { name: 'Commenter ces chiffres' })).not.toBeInTheDocument()
    expect(asked).toEqual([false, true])
  })

  it('says why Claude could not comment, and lets ask again', async () => {
    open(FULL, (posted) => (posted ? Response.json({ detail: 'quota' }, { status: 502 }) : Response.json({ comment: null, problem: null })))
    await userEvent.click(await screen.findByRole('button', { name: 'Commenter ces chiffres' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('La limite d’utilisation de votre compte Claude est atteinte.')
    expect(screen.getByRole('button', { name: 'Commenter ces chiffres' })).toBeEnabled()
  })

  it('has no button where no agent answers', async () => {
    open(FULL)
    await text('Volume d’usage')
    expect(screen.queryByRole('button', { name: 'Commenter ces chiffres' })).not.toBeInTheDocument()
  })
})
