import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it, vi } from 'vitest'
import { Reflection } from './Reflection'
import { activity } from './reflectionActivity'
import { PASSAGES, question } from './reflectionFixture'

it('tells the type first, then each question under its parent, with its calls and what they gave', async () => {
  const { container } = render(
    <Reflection
      data={{
        types: [5, 2],
        questions: [
          question(),
          question({ id: 'q1', parent: 'q0', text: 'Et la mer ?', type: 2, hypothesis: 'Sombre.', verdict: 'refuted', conclusion: { note: 'Elle éclaire.', on: [] },
            found: [{ kind: 'astonishment', note: 'La mer luit (s1_p1).', on: ['fable_1900_PHA_s1_p1'], late: false }, { kind: 'tension', note: 'La brume la cache (s1_p2).', on: [], late: true }],
            steps: [{ tool: 'search', about: 'mer', works: ['Les Phares'], outcome: { count: 1, unit: 'passage', named: ['fable_1900_PHA_s1_p1'] } }] }),
          question({ id: 'q2', parent: 'q0', text: 'Et le port ?' }),
          question({ id: 'q3', parent: 'q1', text: 'Et la brume ?', counter: true, work: 'Navires', start: { note: 'Une brume passe.', points: [{ kind: 'passage', passage: 'fable_1900_PHA_s1_p2' }] } }),
        ],
        aside: [], saying: null, passages: PASSAGES,
      }}
    />,
  )
  expect(screen.getByTestId('types')).toHaveTextContent('Types de question mettre deux notions en rapport ; définir un terme')
  const shown = [...container.querySelectorAll<HTMLElement>('[data-question]')]
  expect(shown.map((q) => q.dataset.question)).toEqual(['q0', 'q1', 'q3', 'q2'])
  // Sub-questions stand inside their question; what rests on them comes after
  expect(shown[1]).toContainElement(shown[2])
  expect(shown[1]).toHaveTextContent(/Je m’attends à.*Je cherche.*Je trouve.*Et la brume.*Navires.*Je pars.*D’un passage.*Les Phares, 1900.*Une brume passe.*Je bute sur.*Je conclus/)
  expect(shown[1]).toHaveTextContent('hypothèse réfutée')
  // The user's question starts from nothing; one that did not record it says so
  expect(screen.getAllByText('Provenance non enregistrée')).toHaveLength(2)
  const sea = within(shown[1])
  await userEvent.click(sea.getByText('Recherche'))
  const [found] = sea.getAllByText('Les Phares').map((title) => title.parentElement!)
  expect(found.closest('details')).toHaveAttribute('open')
  expect(found).toHaveTextContent('Les Phares, 1900, p. 3, § 1')
})

it('names a passage in full, and leaves a short id that two works share', async () => {
  const onOpen = vi.fn()
  const found = [{ kind: 'astonishment' as const, note: 'Le port (s1_p1), la brume (s1_p2).', on: ['fable_1910_NAV_s1_p1'], late: false }]
  const data = { types: [], questions: [question({ found })], aside: [{ note: 'Trop loin : s1_p1.', on: [] }], saying: null, passages: PASSAGES }
  const { container, rerender } = render(<Reflection data={data} />)
  expect(container).toHaveTextContent('Le port (Navires, 1910, page inconnue, § 1), la brume (Les Phares, 1900, p. 4-5, § 2).')
  expect(container).toHaveTextContent('Trop loin : s1_p1.')
  expect(screen.queryAllByRole('button', { hidden: true })).toHaveLength(0)
  rerender(<Reflection data={data} onOpen={onOpen} />)
  await userEvent.click(screen.getByText('Navires'))
  expect(onOpen).toHaveBeenCalledExactlyOnceWith({ kind: 'passage', id: 'fable_1910_NAV_s1_p1' })
})

it('says a question again after a remark', () => {
  render(<Reflection data={{ types: [], questions: [question({ id: 'q1', parent: 'q0', text: 'Et la mer ?', again: true })], aside: [], saying: null, passages: PASSAGES }} />)
  expect(screen.getByText('Je reprends')).toBeInTheDocument()
})

it('is folded at first, tells how far it has got, and keeps the place of a conclusion', () => {
  const going = question({ steps: [
    { tool: 'search', about: 'phare', works: [], outcome: null },
    { tool: 'read_span', about: '', works: [], outcome: null },
  ] })
  const data = { types: [], questions: [going, question({ id: 'q1', parent: 'q0', conclusion: { note: 'Elle éclaire.', on: [] } })], aside: [], saying: null, passages: PASSAGES }
  const { container, rerender } = render(<Reflection data={data} running />)
  expect(container.firstElementChild).not.toHaveAttribute('open')
  expect(screen.getByText(/2 questions, 1 conclusion, 2 recherches et lectures/)).toBeInTheDocument()
  expect(screen.getAllByText('Conclusion à venir')).toHaveLength(1)
  expect(activity(data)).toBe('Lecture (et 1 autre)')
  rerender(<Reflection data={data} />)
  expect(screen.queryByText('Conclusion à venir')).toBeNull()
})

it('marks what the server has not accepted yet', () => {
  const written = question({ draft: true, conclusion: { note: 'Elle éclaire.', on: [], draft: true }, found: [{ kind: 'tension', note: 'La brume gêne.', on: [], late: false }] })
  render(<Reflection data={{ types: [], questions: [written], aside: [], saying: null, passages: PASSAGES }} running />)
  expect(screen.getAllByText('provisoire')).toHaveLength(2)
  expect(screen.getByText('Elle éclaire.').closest('div')).toHaveTextContent('provisoire')
  expect(screen.getByText('La brume gêne.').closest('div')).not.toHaveTextContent('provisoire')
})
