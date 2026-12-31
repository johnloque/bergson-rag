import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AppRoutes } from '../App'
import { LEXICAL_TOOLS } from '../inquiry/model'
import { TOOL_TEXTS, toolName } from '../inquiry/tools'
import { TEXTS, WORKS } from '../lib/works'

afterEach(() => vi.restoreAllMocks())

function open(path: string) {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async () => Response.json({ conversations: [] }))
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('the guide', () => {
  it.each(['/guide', '/presentation', '/guide/utilisation'])('opens from %s, with every tool of the agent', (path) => {
    open(path)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Ce que fait l’agent')
    expect(document.querySelectorAll('.guide-tool')).toHaveLength(TOOL_TEXTS.length)
    const told = new Set(TOOL_TEXTS.map((t) => t.tool))
    expect(told).toEqual(new Set(['search', 'read_span', 'write_trace', ...LEXICAL_TOOLS]))
  })

  it('unfolds a tool: what it does, what it does not prove, what is not established', async () => {
    open('/guide')
    const tool = [...document.querySelectorAll<HTMLElement>('.guide-tool')].find((d) => d.querySelector('.guide-chip')!.textContent!.includes('spécificités'))!
    expect(tool).not.toHaveAttribute('open')
    await userEvent.click(within(tool).getByText('Champ lexical'))
    expect(tool).toHaveAttribute('open')
    expect(within(tool).getByText('Ce qu’il ne prouve pas')).toBeInTheDocument()
    expect(tool.querySelector('.guide-open')).toHaveTextContent('jamais validée')
  })

  it('says when to take the specificities and when the associations', () => {
    open('/guide')
    const told = [...document.querySelectorAll('.guide-tool')].filter((d) => d.textContent!.includes('Quand s’en servir'))
    expect(told.map((d) => d.querySelector('.guide-chip')!.textContent)).toEqual(['Associationsdans la phrase', 'Champ lexicalspécificités'])
    expect(told[0]).toHaveTextContent('Pour examiner un lien entre deux mots')
    expect(told[1]).toHaveTextContent('Pour explorer le champ d’une notion')
  })

  it('leaves no markup and no technical name on the page', () => {
    open('/guide')
    const text = document.querySelector('main')!.textContent!
    expect(text).not.toMatch(/\*|==|\{\{|\}\}|bergson_|undefined/)
    for (const { tool } of TOOL_TEXTS) expect(text).not.toContain(tool === 'search' ? 'search' : tool)
  })

  it('names a tool in one word everywhere, and an unknown one by its own name', () => {
    expect(toolName('lexical_field')).toBe('Champ lexical')
    expect(toolName('new_tool')).toBe('new_tool')
  })
})

describe('addresses of the removed screens', () => {
  it.each(['/recherche', '/recherche/1', '/enquetes', '/c/1/turn/1/chunk/x'])('%s goes back to the start', async (path) => {
    sessionStorage.clear()
    open(path)
    expect(await screen.findByRole('button', { name: 'Commencer' })).toBeInTheDocument()
  })
})

describe('the sources', () => {
  it('shows each work with its facsimile, and the dates of the texts of a collection', async () => {
    open('/guide/sources')
    for (const work of WORKS) {
      expect(screen.getByRole('heading', { name: work.title })).toBeInTheDocument()
      expect(screen.getByRole('link', { name: `Fac-similé de ${work.title} sur Gallica` })).toHaveAttribute('href', `https://gallica.bnf.fr/ark:/12148/${work.facsimile}`)
    }
    const collections = screen.getAllByText(/textes du recueil/)
    expect(collections.map((s) => s.textContent)).toEqual(['Les 7 textes du recueil', 'Les 10 textes du recueil'])
    expect(collections[0].closest('details')!.querySelectorAll('li')).toHaveLength(TEXTS['1919_ES'].length)
    expect(screen.getByRole('heading', { name: 'Ce qui manque' })).toBeInTheDocument()
    expect(document.querySelector('main')!.textContent).not.toMatch(/\*|bergson_/)
  })
})
