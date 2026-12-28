import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { AnswerUse, Monitoring } from '../api/types'
import { AppRoutes } from '../App'
import { INQUIRY } from '../inquiry/model'
import { WORKS } from '../lib/works'

afterEach(() => vi.restoreAllMocks())

const PASSAGES = [172, 286, 216, 436, 230, 276, 237, 311]
const works = (use: Partial<Record<'found' | 'read' | 'cited', number[]>> = {}): Monitoring['works'] =>
  WORKS.map((w, i) => ({
    work_id: w.id, title: w.title, year: w.year, passages: PASSAGES[i],
    found: use.found?.[i] ?? 0, read: use.read?.[i] ?? 0, cited: use.cited?.[i] ?? 0,
  }))
const EMPTY: Monitoring = {
  today: '2026-03-10', activity: [], inquiries: 0, inquiries_with_citations: 0, unreadable_traces: 0,
  works: works(), tools: [],
  trees: { shapes: [], types: {}, untyped: 0, counter_checks: 0, trees_with_counter_check: 0, starts: {}, starts_unrecorded: 0, verdicts: {}, verdicts_unrecorded: 0 },
  answers: [], replays: 0,
  outcomes: { finished: 0, interrupted: 0, failed: 0, running: 0, unfinished: 0 },
}
const answer = (more: Partial<AnswerUse> = {}): AnswerUse => ({
  conversation_id: 3, at: '2026-03-09T10:00:00Z', inquiry: true, status: 'complete', problem: null, cost: 1.2, seconds: 130, ...more,
})
const FULL: Monitoring = {
  ...EMPTY,
  activity: [{ day: '2026-03-08', conversations: 1, messages: 2, inquiries: 0 }, { day: '2026-03-09', conversations: 1, messages: 1, inquiries: 3 }],
  inquiries: 3, inquiries_with_citations: 2,
  works: works({ found: [40, 40, 2, 50, 30, 60, 30, 40], read: [1, 0, 0, 2, 0, 0, 0, 0], cited: [10, 10, 0, 12, 8, 20, 8, 10] }),
  tools: [{ tool: 'search', calls: 20, failed: 2, timed: 18, median_ms: 3200, p95_ms: null }, { tool: 'read_span', calls: 3, failed: 0, timed: 0, median_ms: null, p95_ms: null }, { tool: 'cooccurrence', calls: 40, failed: 0, timed: 40, median_ms: 11, p95_ms: 4100 }],
  trees: {
    shapes: [{ questions: 4, depth: 1 }, { questions: 6, depth: 2 }], types: { 2: 5, 5: 3 }, untyped: 0, counter_checks: 2, trees_with_counter_check: 1,
    starts: { passage: 4, conclusion: 1 }, starts_unrecorded: 5, verdicts: { confirmed: 3, refuted: 1 }, verdicts_unrecorded: 2,
  },
  answers: [answer(), answer({ inquiry: false, cost: null, status: 'stopped', seconds: 8 }), answer({ status: 'failed', problem: 'quota' })],
  outcomes: { finished: 2, interrupted: 0, failed: 0, running: 0, unfinished: 1 },
}

function open(figures: Monitoring | (() => Response)) {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url) =>
    !String(url).endsWith('/monitoring') ? Response.json({ conversations: [] }) : typeof figures === 'function' ? figures() : Response.json(figures),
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

  it('names the book left aside and the one most used, against their part of the corpus', async () => {
    open(FULL)
    const page = await text('L’agent néglige-t-il des livres ?')
    expect(page).toContain('Le plus en retrait est Le rire : aucun passage cité sur 78, alors qu’il fait 10 % du corpus.')
    expect(page).toContain('Le plus sollicité est Durée et simultanéité : 26 % des passages cités, pour 13 % du corpus.')
    expect(page).toContain('Les citations viennent de 2 enquêtes ; une autre, ancienne ou sans réponse finale, n’en a pas enregistré.')
  })

  it('gives numbers and no share when the passages are few', async () => {
    open(FULL)
    expect(await text('L’agent néglige-t-il des livres ?')).toContain('3 en tout. Moins de 50 : trop peu pour comparer au corpus.')
    const read = screen.getByRole('img', { name: /2 passages lus/ })
    expect(read).toHaveAccessibleName('2 passages lus, L\'Évolution créatrice')
    expect(read.querySelectorAll('.pile-units i')).toHaveLength(2)
  })

  it('says that citations were not recorded, and never shows them as zeros', async () => {
    open({ ...FULL, inquiries_with_citations: 0, works: works({ found: [9, 9, 9, 9, 9, 9, 9, 9] }) })
    expect(await text('L’agent néglige-t-il des livres ?')).toContain('Non enregistré : ces enquêtes n’ont pas gardé leurs citations.')
    expect(screen.queryByRole('img', { name: /passages? cité/ })).not.toBeInTheDocument()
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
    await text('Au fil du temps')
    const said = INQUIRY.replace(/\s/g, ' ')
    expect(screen.getByText(said, { exact: false })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('link', { name: 'Voir un exemple dans le guide' }))
    expect(await screen.findByRole('heading', { name: 'Ce qu’est une enquête' })).toBeInTheDocument()
    expect(screen.getByText(said, { exact: false })).toBeInTheDocument()
  })

  it('leaves the trees out when no question was divided', async () => {
    open({ ...FULL, trees: EMPTY.trees })
    await text('Les outils de l’agent')
    expect(screen.queryByText('Les arbres de questions')).not.toBeInTheDocument()
  })

  it('is one stop of the Tab key per chart, then the arrows; Escape hides the words', async () => {
    const user = userEvent.setup()
    open(FULL)
    await text('L’agent néglige-t-il des livres ?')
    const pile = screen.getByRole('group', { name: /Passages de chaque livre/ })
    const marks = within(pile).getAllByRole('img')
    expect(marks.filter((m) => m.tabIndex === 0)).toEqual([marks[0]])
    marks[0].focus()
    await user.keyboard('{ArrowRight}')
    expect(marks[1]).toHaveFocus()
    expect(await screen.findByRole('tooltip')).toHaveTextContent('1 passage lu')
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
    expect(await screen.findByText('Au fil du temps')).toBeInTheDocument()
  })
})
