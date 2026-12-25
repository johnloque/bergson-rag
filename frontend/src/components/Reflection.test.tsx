import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, it } from 'vitest'
import { Reflection } from './Reflection'
import { activity } from './reflectionActivity'
import { question } from './reflectionFixture'

it('tells the type first, then each question under its parent, with its calls and what they gave', async () => {
  const { container } = render(
    <Reflection
      data={{
        types: [5, 2],
        questions: [
          question(),
          question({ id: 'q1', parent: 'q0', text: 'Et la mer ?', type: 2, hypothesis: 'Sombre.', verdict: 'refuted', conclusion: 'Elle éclaire.',
            found: [{ kind: 'astonishment', note: 'La mer luit.', late: false }, { kind: 'tension', note: 'La brume la cache.', late: true }],
            steps: [{ tool: 'search', about: 'mer', works: ['Les Phares'], outcome: { count: 1, unit: 'passage', named: ['Les Phares (1900), p. 3'] } }] }),
          question({ id: 'q2', parent: 'q0', text: 'Et le port ?' }),
          question({ id: 'q3', parent: 'q1', text: 'Et la brume ?', counter: true, born: 'Une brume passe.' }),
        ],
        aside: [], saying: null,
      }}
    />,
  )
  expect(screen.getByTestId('types')).toHaveTextContent('Types de question mettre deux notions en rapport ; définir un terme')
  const shown = [...container.querySelectorAll<HTMLElement>('[data-question]')]
  expect(shown.map((q) => q.dataset.question)).toEqual(['q0', 'q1', 'q3', 'q2'])
  // Sub-questions stand inside their question; what rests on them comes after
  expect(shown[1]).toContainElement(shown[2])
  expect(shown[1]).toHaveTextContent(/Je m’attends à.*Je cherche.*Je trouve.*Et la brume.*Parce que.*Je bute sur.*Je conclus/)
  expect(shown[1]).toHaveTextContent('hypothèse réfutée')
  const sea = within(shown[1])
  await userEvent.click(sea.getByText('Recherche'))
  expect(sea.getByText('Les Phares (1900), p. 3').closest('details')).toHaveAttribute('open')
})

it('says a question again after a remark', () => {
  render(<Reflection data={{ types: [], questions: [question({ id: 'q1', parent: 'q0', text: 'Et la mer ?', again: true })], aside: [], saying: null }} />)
  expect(screen.getByText('Je reprends')).toBeInTheDocument()
})

it('is folded at first, tells how far it has got, and keeps the place of a conclusion', () => {
  const going = question({ steps: [
    { tool: 'search', about: 'phare', works: [], outcome: null },
    { tool: 'read_span', about: '', works: [], outcome: null },
  ] })
  const data = { types: [], questions: [going, question({ id: 'q1', parent: 'q0', conclusion: 'Elle éclaire.' })], aside: [], saying: null }
  const { container, rerender } = render(<Reflection data={data} running />)
  expect(container.firstElementChild).not.toHaveAttribute('open')
  expect(screen.getByText(/2 questions, 1 conclusion, 2 recherches et lectures/)).toBeInTheDocument()
  expect(screen.getAllByText('Conclusion à venir')).toHaveLength(1)
  expect(activity(data)).toBe('Lecture (et 1 autre)')
  rerender(<Reflection data={data} />)
  expect(screen.queryByText('Conclusion à venir')).toBeNull()
})
