import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { CallJournal, InquiryAnswer, PassagePath, QuestionTree, TermWindow } from '.'
import { BOAT, FOG, LIGHT, SEA, inquiry, olderInquiry } from './fixture'

describe('InquiryAnswer', () => {
  it('sends the passage or the term clicked', async () => {
    const onOpen = vi.fn()
    render(<InquiryAnswer inquiry={inquiry()} onOpen={onOpen} />)
    await userEvent.click(screen.getByRole('button', { name: 'Lumières, 1900, p.\u00a03, §\u00a01' }))
    await userEvent.click(screen.getByRole('button', { name: /la mer, et non le port/ }))
    await userEvent.click(screen.getByRole('button', { name: 'phares' }))
    expect(onOpen.mock.calls.map(([t]) => t)).toEqual([
      { kind: 'passage', id: LIGHT },
      { kind: 'passage', id: LIGHT },
      { kind: 'term', term: 'phare' },
    ])
  })

  it('opens a quote from the keyboard', async () => {
    const onOpen = vi.fn()
    render(<InquiryAnswer inquiry={inquiry()} onOpen={onOpen} />)
    screen.getByRole('button', { name: /la mer, et non le port/ }).focus()
    await userEvent.keyboard('{Enter}')
    expect(onOpen).toHaveBeenCalledWith({ kind: 'passage', id: LIGHT })
  })

  it('says the final page is not recorded, and gives the last answer noted', () => {
    render(<InquiryAnswer inquiry={olderInquiry()} onOpen={() => {}} />)
    expect(screen.getByText(/page finale n’est pas enregistrée/)).toBeInTheDocument()
    expect(screen.getByText('La mer, à qui la regarde.')).toBeInTheDocument()
  })
})

describe('QuestionTree', () => {
  const head = (name: RegExp) => screen.getByRole('button', { name })

  it('shows the last verdict of each question and what it starts from', () => {
    render(<QuestionTree inquiry={inquiry()} onOpen={() => {}} />)
    expect(head(/Question de départ/)).toHaveTextContent('Question de départ : Que montre le phare ?')
    expect(head(/Éclaire-t-il/)).toHaveTextContent('hypothèse confirmée')
    expect(head(/brume/)).toHaveTextContent('contre-épreuve')
    expect(head(/brume/)).toHaveTextContent('hypothèse réfutée')
    expect(head(/Qui le voit/)).toHaveTextContent('Lumières')
    expect(head(/Qui le voit/)).toHaveTextContent('sans réponse')
  })

  it('shows at a glance what a question starts from, and opens it', async () => {
    const onOpen = vi.fn()
    render(<QuestionTree inquiry={inquiry()} onOpen={onOpen} />)
    const under = (name: RegExp) => within(head(name).closest<HTMLElement>('.inq-node')!)
    const ships = under(/navires/)
    expect(ships.getByText('Part d’un résultat').parentElement).toHaveTextContent(/Emplois\s*par œuvre/)
    expect(ships.getByText(/aucun emploi dans/)).toHaveTextContent('« phare » : aucun emploi dans Navires')
    expect(ships.getByText('Les navires n’en parlent pas.')).toBeInTheDocument()
    expect(ships.getByText('Une autre question part du même endroit.')).toBeInTheDocument()
    await userEvent.click(ships.getByRole('button', { name: 'Ouvrir' }))
    expect(onOpen).toHaveBeenCalledWith({ kind: 'term', term: 'phare', view: 'uses' })
    const seen = under(/Qui le voit/)
    expect(seen.getByText(/compte rendu de lecture sur/)).toHaveTextContent('« Éclaire-t-il la mer ? »')
    await userEvent.click(seen.getByText('Part d’une conclusion'))
    expect(seen.getByText('Note générale.')).toBeVisible()
    expect(under(/Éclaire-t-il/).getByText('Provenance non enregistrée')).toBeInTheDocument()
    expect(under(/Question de départ/).queryByText('Provenance non enregistrée')).toBeNull()
  })

  it('marks a query that nearly repeats a passage not read yet', async () => {
    render(<QuestionTree inquiry={inquiry()} onOpen={() => {}} />)
    await userEvent.click(head(/brume/))
    expect(screen.getByText(/Reprend presque les mots/)).toHaveTextContent('Navires, 1910')
  })

  it('gives the last answer, the replaced one apart, and each word by its source', async () => {
    const onOpen = vi.fn()
    render(<QuestionTree inquiry={inquiry()} onOpen={onOpen} />)
    await userEvent.click(head(/Éclaire-t-il/))
    expect(screen.getByRole('heading', { name: 'Réponse' }).nextSibling).toHaveTextContent('Il éclaire la mer.')
    expect(screen.getByText('Première réponse.').closest('details')).toHaveTextContent('remplacées')
    expect(screen.getByText(/selon l’agent/)).toHaveTextContent('gardien de phare')
    expect(screen.getByText(/rendu puis repris/)).toHaveTextContent('lampe » (« lampes »)')
    expect(screen.getByText(/Parle du moteur/)).toBeInTheDocument()
    await userEvent.click(screen.getAllByRole('button', { name: 'phare' })[0])
    expect(onOpen).toHaveBeenCalledWith({ kind: 'term', term: 'phare' })
  })

  it('unfolds the question to reveal', () => {
    render(
      <QuestionTree inquiry={inquiry()} onOpen={() => {}} highlight={{ ids: ['q2'], reason: 'Choisie' }} reveal="a" />,
    )
    expect(head(/brume/)).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByRole('status')).toHaveTextContent('Choisie')
  })

  it('shows an older trace, its hypotheses included, and says what it lacks', async () => {
    render(<QuestionTree inquiry={olderInquiry()} onOpen={() => {}} />)
    expect(screen.getByText(/format ancien/)).toBeInTheDocument()
    await userEvent.click(head(/Éclaire-t-il/))
    expect(screen.getByText('Oui.')).toBeInTheDocument()
    expect(screen.queryByText(/^hypothèse/)).not.toBeInTheDocument()
  })
})

describe('CallJournal', () => {
  it('stays folded, then gives the calls in their order, each leading to its question', async () => {
    const onOpen = vi.fn()
    render(<CallJournal inquiry={inquiry()} onOpen={onOpen} />)
    const box = screen.getByText('Le journal des démarches').closest('details')!
    expect(box.open).toBe(false)
    await userEvent.click(screen.getByText('Le journal des démarches'))
    expect(box.open).toBe(true)
    const lines = screen.getAllByRole('listitem')
    expect(lines.map((l) => l.querySelector('.inq-tool')!.firstChild!.textContent)).toEqual([
      'Champ lexical', 'Emplois', 'Recherche', 'Lecture', 'Recherche',
    ])
    expect(lines[2]).toHaveTextContent('2 passages rendus, dont 1 cité dans la réponse')
    expect(lines[4]).toHaveTextContent('dans Navires')
    expect(lines[4]).toHaveTextContent('2 passages rendus, aucun cité dans la réponse')
    await userEvent.click(within(lines[3]).getByRole('button', { name: /Qui le voit/ }))
    expect(onOpen).toHaveBeenLastCalledWith({ kind: 'questions', ids: ['q3'] })
    await userEvent.click(within(lines[0]).getByRole('button', { name: 'Question de départ' }))
    expect(onOpen).toHaveBeenLastCalledWith({ kind: 'questions', ids: ['q0'] })
  })

  it('reads an older trace, and does not say « none cited » where nothing was recorded', () => {
    render(<CallJournal inquiry={olderInquiry()} onOpen={() => {}} />)
    expect(screen.getByText('5 démarches, dans l’ordre où elles ont eu lieu')).toBeInTheDocument()
    expect(screen.queryByText(/dans la réponse/)).not.toBeInTheDocument()
  })

  it('reads a failed call, and shows nothing when there is no call', () => {
    const data = inquiry()
    data.trace.calls = [{ id: 'c1', question: 'q1', tool: 'search', arguments: { query: 'phare' }, returned: null, failed: true }]
    const { container, unmount } = render(<CallJournal inquiry={data} onOpen={() => {}} />)
    expect(container).toHaveTextContent('(échec)')
    expect(container).not.toHaveTextContent('rendu')
    unmount()
    const none = inquiry()
    none.trace.calls = []
    expect(render(<CallJournal inquiry={none} onOpen={() => {}} />).container).toBeEmptyDOMElement()
  })
})

describe('PassagePath', () => {
  it('goes from the question to the answer and names its sources', () => {
    render(<PassagePath inquiry={inquiry()} passage={LIGHT} onOpen={() => {}} />)
    const text = document.body.textContent!
    const order = ['Que montre le phare', 'Éclaire-t-il', 'dit reprendre « gardien de phare »', 'redit « lampes »',
      'lampes du gardien', 'rang 2 sur 2', 'Lumières, 1900, p.\u00a03, §\u00a01', 'Opposition', 'La mer, pas le port.',
      'Il éclaire la mer.', 'La mer, à qui la regarde.', 'Dans la réponse']
    expect(order.map((s) => text.indexOf(s))).toEqual(order.map((s) => text.indexOf(s)).toSorted((a, b) => a - b))
    expect(order.every((s) => text.includes(s))).toBe(true)
  })

  it('claims nothing the trace does not hold', () => {
    render(<PassagePath inquiry={inquiry()} passage={SEA} onOpen={() => {}} />)
    expect(screen.getByText(/ne dit pas ce que l’agent a retenu/)).toBeInTheDocument()
    expect(screen.getByText(/a signalé/)).toBeInTheDocument()
    expect(screen.getByText(/dit s’appuyer sur d’autres étapes/)).toBeInTheDocument()
  })

  it('asks for the text when it is unfolded, and marks its quotes', async () => {
    const onRead = vi.fn()
    const { rerender } = render(<PassagePath inquiry={inquiry()} passage={BOAT} onOpen={() => {}} onRead={onRead} />)
    const details = screen.getByText('Lire le passage').closest('details')!
    details.open = true
    details.dispatchEvent(new Event('toggle'))
    expect(onRead).toHaveBeenCalledWith(BOAT)
    const marks = [{ kind: 'inquiry' as const, start: 0, end: 9 }, { kind: 'answer' as const, start: 3, end: 9 }]
    rerender(
      <PassagePath inquiry={inquiry()} passage={BOAT} onOpen={() => {}} text={{ passage_id: BOAT, text: 'Le navire part.', marks }} />,
    )
    const box = document.querySelector<HTMLElement>('.inq-text')!
    expect(box).toHaveTextContent('Le navire part.')
    expect([...box.querySelectorAll('mark')].map((m) => [m.textContent, m.className])).toEqual([
      ['Le ', 'is-inquiry'],
      ['navire', ''],
    ])
  })
})

describe('TermWindow', () => {
  it('sends back to the questions the term led to', async () => {
    const onOpen = vi.fn()
    render(<TermWindow inquiry={inquiry()} term="phare" onOpen={onOpen} />)
    await userEvent.click(screen.getByRole('button', { name: /Les voir dans l’arbre/ }))
    expect(onOpen).toHaveBeenCalledWith({
      kind: 'questions', ids: ['q1', 'q3', 'q4', 'q2'], reason: 'Questions qui reprennent « phare » ou ce qui fut rendu pour lui',
    })
    expect(screen.getByText(/calculé à l’affichage/)).toBeInTheDocument()
  })

  it('sorts the specificities either way', async () => {
    render(<TermWindow inquiry={inquiry()} term="phare" onOpen={() => {}} />)
    await userEvent.click(screen.getByRole('tab', { name: 'Spécificités' }))
    expect(screen.getByText('Quand s’en servir')).toBeInTheDocument()
    const words = () => screen.getAllByText(/^(lampe|navire)$/).map((e) => e.textContent)
    expect(words()).toEqual(['lampe', 'navire'])
    await userEvent.click(screen.getByRole('button', { name: 'fréquence absolue' }))
    expect(words()).toEqual(['navire', 'lampe'])
  })

  it('sorts the uses by work by date, by number or by rate, and draws what it sorts by', async () => {
    const data = inquiry()
    data.works = { ...data.works, a: 'Alpha', b: 'Bêta', c: 'Gamma' }
    const counts = [['a', 5, 0.5], ['b', 30, 1.5], ['c', 10, 4]] as const
    data.trace.calls.find((c) => c.tool === 'uses_by_work')!.result = {
      occurrences: 45, passages: 20,
      works: counts.map(([work_id, occurrences, per_10000_words]) => ({ work_id, occurrences, per_10000_words, passages: 1 })),
    }
    render(<TermWindow inquiry={data} term="phare" onOpen={() => {}} />)
    await userEvent.click(screen.getByRole('tab', { name: 'Emplois par œuvre' }))
    const rows = () => [...document.querySelectorAll('.inq-row')].map((r) => r.textContent)
    expect(rows()).toEqual(['Alpha5', 'Bêta30', 'Gamma10'])
    await userEvent.click(screen.getByRole('button', { name: 'nombre d’emplois' }))
    expect(rows()).toEqual(['Bêta30', 'Gamma10', 'Alpha5'])
    await userEvent.click(screen.getByRole('button', { name: 'fréquence pour 10 000 mots' }))
    expect(rows()).toEqual(['Gamma4', 'Bêta1,5', 'Alpha0,5'])
    expect(document.querySelector<HTMLElement>('.inq-row .inq-bar')!.style.width).toBe('100%')
  })

  it('does not say « none » where the trace did not record', async () => {
    const old = olderInquiry()
    old.computed.leads_opened = {}
    render(<TermWindow inquiry={old} term="phare" onOpen={() => {}} />)
    expect(screen.getByText(/on ne peut pas savoir/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('tab', { name: 'Emplois par œuvre' }))
    expect(within(screen.getByRole('tabpanel')).getByText(/n’est pas enregistrée/)).toBeInTheDocument()
  })

  it('opens a term that led nowhere on its analysis', () => {
    const data = inquiry()
    data.trace.calls = data.trace.calls.slice(0, 1)
    data.computed.starts = {}
    data.computed.words_taken_up = {}
    render(<TermWindow inquiry={data} term="Phare" onOpen={() => {}} />)
    expect(screen.getByRole('tab', { name: 'Spécificités' })).toHaveAttribute('aria-selected', 'true')
  })

  it('offers an analysis the agent did not ask for, and says he did not see it', async () => {
    const onCompute = vi.fn()
    const props = { inquiry: inquiry(), term: 'phare', onOpen: () => {}, onCompute }
    const { rerender } = render(<TermWindow {...props} />)
    await userEvent.click(screen.getByRole('tab', { name: 'Mots voisins' }))
    expect(screen.getByText(/n’a pas demandé cette analyse/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Calculer maintenant' }))
    expect(onCompute).toHaveBeenCalledWith('neighbours')
    const result = { neighbours: [{ word: 'fanal', similarity: 0.7 }] }
    rerender(<TermWindow {...props} computed={{ neighbours: { tool: 'lexical_field', arguments: { terms: ['phare'] }, result } }} />)
    expect(screen.getByRole('status')).toHaveTextContent('L’agent n’a pas vu ces chiffres')
    expect(screen.getByText('fanal')).toBeInTheDocument()
    rerender(<TermWindow {...props} computed={{ neighbours: 'failed' }} />)
    expect(screen.getByRole('alert')).toHaveTextContent('a échoué')
  })

  it('links a query that says the term again', () => {
    const data = inquiry()
    data.trace.calls = [data.trace.calls[0], { ...data.trace.calls[2], from_words: undefined }]
    data.computed.starts = {}
    data.computed.words_taken_up = {}
    data.computed.terms_said_again = { c3: { source: 'recorded', terms: [{ term: 'phare', calls: ['c1'], as: 'phares' }] } }
    render(<TermWindow inquiry={data} term="phare" onOpen={() => {}} />)
    expect(screen.getByText(/^le mot demandé/)).toBeInTheDocument()
    expect(screen.queryByText(/calculé à l’affichage/)).not.toBeInTheDocument()
  })

  it('dims the branches of a row that the box under the pointer does not belong to', async () => {
    render(<TermWindow inquiry={inquiry()} term="phare" onOpen={() => {}} />)
    const row = [...document.querySelectorAll('.inq-flow')].at(-1)!
    const box = (id: string) => row.querySelector(`[data-node="passage:${id}"]`)!
    await userEvent.hover(box(FOG))
    expect(row).toHaveClass('is-focused')
    expect(box(FOG)).toHaveClass('is-on')
    expect(box(BOAT)).not.toHaveClass('is-on')
    expect(document.querySelectorAll('.is-focused')).toHaveLength(1)
    await userEvent.unhover(box(FOG))
    expect(row).not.toHaveClass('is-focused')
  })

  it('says in each tab what question it answers', async () => {
    const data = inquiry()
    data.trace.calls.push({ id: 'c6', question: 'q1', tool: 'sort_uses', arguments: { term: 'phare' }, returned: [] })
    render(<TermWindow inquiry={data} term="phare" onOpen={() => {}} />)
    const asked = []
    for (const tab of screen.getAllByRole('tab')) {
      await userEvent.click(tab)
      asked.push(document.querySelector('.inq-why strong')!.textContent)
    }
    expect(new Set(asked).size).toBe(6)
    expect(screen.queryByRole('button', { name: 'Calculer maintenant' })).not.toBeInTheDocument()
  })

  it('shows the associations and the groups of uses with what they are worth', async () => {
    const data = inquiry()
    const lead = { passage_id: SEA, extract: 'le phare et la mer' }
    data.trace.calls.push(
      {
        id: 'c6', question: 'q1', tool: 'cooccurrence', arguments: { terms: ['phare'] }, returned: [],
        result: { partners: [{ word: 'mer', shared: 11, expected: 0.1, g2: 80, fragile: false, by_work: [], lead }] },
      },
      {
        id: 'c7', question: 'q1', tool: 'sort_uses', arguments: { term: 'phare' }, returned: [],
        result: {
          occurrences: 24, silhouette: 0.087, silhouette_without_groups: 0.145,
          groups: [{ occurrences: 17, works: { '1900_LUM': 17 }, forms: { phare: 17 }, central: [lead] }, { occurrences: 7 }],
        },
      },
    )
    const onOpen = vi.fn()
    render(<TermWindow inquiry={data} term="phare" onOpen={onOpen} />)
    await userEvent.click(screen.getByRole('tab', { name: 'Associations' }))
    expect(screen.getByText('mer').closest('.inq-item')).toHaveTextContent('11 phrases communes0,1 attendue par hasard')
    await userEvent.click(screen.getByRole('button', { name: /Lumières/ }))
    expect(onOpen).toHaveBeenCalledWith({ kind: 'passage', id: SEA })
    await userEvent.click(screen.getByRole('tab', { name: 'Types d’emploi' }))
    expect(screen.getByText(/0,087, contre 0,145/)).toBeInTheDocument()
    expect(screen.getByText(/n’est pas plus net/)).toBeInTheDocument()
    expect(screen.getByText('Groupe 2')).toBeInTheDocument()
  })
})
