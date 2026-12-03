import { describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes, useParams } from 'react-router-dom'
import { AnswerCard } from './AnswerCard'
import type { EvaluateResponse } from '../api/types'

function makeEvaluation(shouldAutoExpand: boolean): EvaluateResponse {
  return {
    structural: {
      citations: [],
      unknown_citations: [],
      has_citation: true,
      fabricated_titles: [],
      title_year_mismatches: [],
      passed: true,
    },
    faithfulness: { score: 1, model: 'judge', claims: [], segments: [] },
    should_auto_expand: shouldAutoExpand,
  }
}

type SegmentFixture = {
  text: string
  claims: { statement: string; supported: boolean | null; reason: string | null }[]
}

// An evaluation whose segments are located in `answer` by their raw text,
// the way the backend cuts them (src/generation/segmentation.py) — ids in
// order, offsets into the raw markdown.
function evaluationWithSegments(answer: string, fixtures: SegmentFixture[]): EvaluateResponse {
  const segments = fixtures.map((f, id) => {
    const start = answer.indexOf(f.text)
    if (start === -1) throw new Error(`segment not in answer: ${f.text}`)
    return { id, text: f.text, start, end: start + f.text.length }
  })
  const claims = fixtures.flatMap((f, id) => f.claims.map((c) => ({ ...c, segment_id: id })))
  return {
    structural: {
      citations: [],
      unknown_citations: [],
      has_citation: true,
      fabricated_titles: [],
      title_year_mismatches: [],
      passed: true,
    },
    faithfulness: { score: 1, model: 'judge', claims, segments },
    should_auto_expand: claims.every((c) => c.supported === true),
  }
}

describe('AnswerCard collapsed state', () => {
  it.each<[boolean]>([[true], [false]])(
    'always renders collapsed first regardless of should_auto_expand (%s)',
    (hasEvaluation) => {
      render(
        <AnswerCard
          answer="Une réponse."
          evaluation={hasEvaluation ? makeEvaluation(false) : null}
          evaluationStatus={hasEvaluation ? 'done' : 'idle'}
          revealed={false}
          onReveal={() => {}}
        />,
      )
      expect(screen.getByText('Lire quand même')).toBeInTheDocument()
      expect(screen.getByTestId('answer-content')).toHaveStyle({ filter: 'blur(5px)' })
    },
  )
})

describe('AnswerCard confidence gauge removal', () => {
  it('never renders the confidence gauge, expanded or collapsed', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={makeEvaluation(true)}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(screen.getByTestId('answer-content')).toHaveStyle({ filter: 'none' })
    expect(screen.queryByText('Confiance du retrieval')).not.toBeInTheDocument()
    expect(screen.queryByRole('img', { name: /Confiance :/ })).not.toBeInTheDocument()
  })
})

describe('AnswerCard reveal behavior', () => {
  it('un-blurs immediately on "Lire quand même" without an evaluation yet', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={null}
        evaluationStatus="pending"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(screen.queryByText('Lire quand même')).not.toBeInTheDocument()
    expect(screen.getByTestId('answer-content')).toHaveStyle({ filter: 'none' })
    expect(screen.queryByText('Confiance du retrieval')).not.toBeInTheDocument()
  })

  it('applies faithfulness annotations once evaluation resolves, without re-blurring', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={makeEvaluation(false)}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(screen.getByTestId('answer-content')).toHaveStyle({ filter: 'none' })
    expect(screen.queryByText('Confiance du retrieval')).not.toBeInTheDocument()
  })

  it('calls onReveal when the button is clicked', () => {
    const onReveal = vi.fn()
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={null}
        evaluationStatus="idle"
        revealed={false}
        onReveal={onReveal}
      />,
    )
    screen.getByText('Lire quand même').click()
    expect(onReveal).toHaveBeenCalledOnce()
  })
})

describe('AnswerCard full-endorsement statement', () => {
  function evaluationWithClaims(claims: EvaluateResponse['faithfulness']['claims']): EvaluateResponse {
    return {
      structural: {
      citations: [],
      unknown_citations: [],
      has_citation: true,
      fabricated_titles: [],
      title_year_mismatches: [],
      passed: true,
    },
      faithfulness: { score: claims.every((c) => c.supported) ? 1 : 0.5, model: 'judge', claims, segments: [] },
      should_auto_expand: claims.every((c) => c.supported),
    }
  }

  it('states explicitly that the answer is fully endorsed once every claim is supported', () => {
    render(
      <AnswerCard
        answer="Une réponse fondée."
        evaluation={evaluationWithClaims([
          { statement: 'A', supported: true, reason: 'ok', segment_id: null },
          { statement: 'B', supported: true, reason: 'ok', segment_id: null },
        ])}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(screen.getByText('Réponse intégralement confirmée par les passages cités.')).toBeInTheDocument()
    expect(screen.queryByText(/non retrouvé tel quel/)).not.toBeInTheDocument()
  })

  it('does not claim full endorsement when a claim is unsupported', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={evaluationWithClaims([
          { statement: 'A', supported: true, reason: 'ok', segment_id: null },
          { statement: 'B', supported: false, reason: 'non étayé', segment_id: null },
        ])}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(
      screen.queryByText('Réponse intégralement confirmée par les passages cités.'),
    ).not.toBeInTheDocument()
  })

  it('does not claim full endorsement when no claims were extracted', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={evaluationWithClaims([])}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(
      screen.queryByText('Réponse intégralement confirmée par les passages cités.'),
    ).not.toBeInTheDocument()
  })

  // Layer 2 (the faithfulness judge) can score an answer fully supported
  // while missing a Layer 1 title/year failure entirely — the real Q002
  // case that motivated check_title_fabrication
  // (docs/legacy/anti_hallucination_guardrails.md). "Fully confirmed" must not be
  // claimed on Layer 2's verdict alone once Layer 1 disagrees, even though
  // this scenario is normally hidden behind the collapsed/blurred state
  // (should_auto_expand already accounts for both flags) — it becomes
  // visible if the user forces a reveal via "Lire quand même".
  it('does not claim full endorsement when Layer 1 flagged a fabricated title, even if every claim is supported', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={{
          structural: {
            citations: [],
            unknown_citations: [],
            has_citation: true,
            fabricated_titles: ['Le comique de caractère'],
            title_year_mismatches: [],
            passed: false,
          },
          faithfulness: {
            score: 1,
            model: 'judge',
            claims: [{ statement: 'A', supported: true, reason: 'ok', segment_id: null }],
            segments: [],
          },
          should_auto_expand: false,
        }}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(
      screen.queryByText('Réponse intégralement confirmée par les passages cités.'),
    ).not.toBeInTheDocument()
  })

  it('does not claim full endorsement when Layer 1 flagged a title/year mismatch, even if every claim is supported', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={{
          structural: {
            citations: [],
            unknown_citations: [],
            has_citation: true,
            fabricated_titles: [],
            title_year_mismatches: [
              { title: "L'évolution créatrice", work_id: '1907_EC', correct_year: 1907, claimed_years: [1934] },
            ],
            passed: false,
          },
          faithfulness: {
            score: 1,
            model: 'judge',
            claims: [{ statement: 'A', supported: true, reason: 'ok', segment_id: null }],
            segments: [],
          },
          should_auto_expand: false,
        }}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(
      screen.queryByText('Réponse intégralement confirmée par les passages cités.'),
    ).not.toBeInTheDocument()
  })
})

describe('AnswerCard markdown rendering', () => {
  it('renders markdown syntax (bold, list) as formatted elements, not raw text', () => {
    const { container } = render(
      <AnswerCard
        answer={'**Bergson** distingue deux notions :\n\n- la durée\n- le temps spatialisé'}
        evaluation={null}
        evaluationStatus="idle"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(container.querySelector('strong')?.textContent).toBe('Bergson')
    const items = container.querySelectorAll('li')
    expect(items).toHaveLength(2)
    expect(items[0].textContent).toBe('la durée')
    expect(items[1].textContent).toBe('le temps spatialisé')
    // Not shown as literal, un-rendered markdown syntax.
    expect(screen.queryByText(/\*\*Bergson\*\*/)).not.toBeInTheDocument()
  })

  // A checked sentence partly inside a bold run: the sentence span is split
  // around the markdown formatting (lib/segmentPlugin.ts) rather than
  // clobbering it, and stays a single keyboard stop.
  it('colors a sentence partly inside a bolded phrase without breaking the bold', () => {
    const answer = '**Bergson est né à Paris en 1859** selon sa biographie officielle.'
    const { container } = render(
      <AnswerCard
        answer={answer}
        evaluation={evaluationWithSegments(answer, [
          { text: answer, claims: [{ statement: 'x', supported: false, reason: 'non étayé' }] },
        ])}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    const strong = container.querySelector('strong')
    expect(strong!.textContent).toBe('Bergson est né à Paris en 1859')
    expect(strong!.querySelector('[data-segment-id="0"]')?.textContent).toBe('Bergson est né à Paris en 1859')
    const runs = container.querySelectorAll('[data-segment-id="0"]')
    expect(Array.from(runs, (r) => r.textContent).join('')).toBe(
      'Bergson est né à Paris en 1859 selon sa biographie officielle.',
    )
    expect(container.querySelectorAll('[data-segment-id="0"][tabindex="0"]')).toHaveLength(1)
  })

  it('colors each list item sentence by its own verdicts, and leaves claimless sentences plain', () => {
    const answer = 'Deux points :\n\n- Bergson est né à Paris en 1859.\n- Il meurt en 1941.'
    const { container } = render(
      <AnswerCard
        answer={answer}
        evaluation={evaluationWithSegments(answer, [
          { text: 'Deux points :', claims: [] },
          { text: 'Bergson est né à Paris en 1859.', claims: [{ statement: 'x', supported: false, reason: 'r' }] },
          { text: 'Il meurt en 1941.', claims: [{ statement: 'y', supported: true, reason: 'r' }] },
        ])}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    const items = container.querySelectorAll('li')
    expect(items[0].querySelector('[data-segment-status="unsupported"]')?.textContent).toBe(
      'Bergson est né à Paris en 1859.',
    )
    expect(items[1].querySelector('[data-segment-status="supported"]')?.textContent).toBe('Il meurt en 1941.')
    expect(container.querySelector('[data-segment-id="0"]')).toBeNull()
  })

  it("maps a list item's continuation line back to its sentence despite the stripped indent", () => {
    const answer = '- Premier point\n  qui continue.'
    const { container } = render(
      <AnswerCard
        answer={answer}
        evaluation={evaluationWithSegments(answer, [
          { text: 'Premier point\n  qui continue.', claims: [{ statement: 'x', supported: true, reason: 'r' }] },
        ])}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(container.querySelector('li')!.textContent).toBe('Premier point\nqui continue.')
    expect(container.querySelector('[data-segment-id="0"]')?.textContent).toBe('Premier point\nqui continue.')
  })
})

describe('AnswerCard evaluation failure', () => {
  it('never shows "Vérifié" when /evaluate errored, and offers a retry', () => {
    const onEvaluate = vi.fn()
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={null}
        evaluationStatus="error"
        revealed={false}
        onReveal={() => {}}
        onEvaluate={onEvaluate}
      />,
    )
    expect(screen.queryByText('Vérifié')).not.toBeInTheDocument()
    expect(screen.getByText('Vérification indisponible')).toBeInTheDocument()
    screen.getByText('Réessayer la vérification').click()
    expect(onEvaluate).toHaveBeenCalledOnce()
  })
})

describe('AnswerCard manual evaluation trigger', () => {
  it('offers an "Évaluer" button once the answer is generated, and never auto-runs', () => {
    const onEvaluate = vi.fn()
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={null}
        evaluationStatus="idle"
        revealed={false}
        onReveal={() => {}}
        onEvaluate={onEvaluate}
      />,
    )
    screen.getByText('Évaluer').click()
    expect(onEvaluate).toHaveBeenCalledOnce()
  })

  it('hides the "Évaluer" button while an evaluation is already in flight', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={null}
        evaluationStatus="pending"
        revealed={false}
        onReveal={() => {}}
        onEvaluate={() => {}}
      />,
    )
    expect(screen.queryByText('Évaluer')).not.toBeInTheDocument()
  })
})

// `feat/clickable-citations`: a `[chunk_id]` inline citation becomes a
// clickable link to Screen 4 (routes/ChunkDetail.tsx), gated on whether
// that chunk_id is one of the generation's own input chunk ids — the same
// set Layer 1 (src/generation/guardrail.py's check_structure) checks it
// against. Since `feat/citations-clickable-at-generation` this no longer
// waits for an evaluation, and the pill replaces the brackets.
describe('AnswerCard citation links', () => {
  function evaluationWith(
    opts: {
      unknownCitations?: string[]
      claims?: EvaluateResponse['faithfulness']['claims']
      segments?: EvaluateResponse['faithfulness']['segments']
    } = {},
  ): EvaluateResponse {
    const claims = opts.claims ?? []
    return {
      structural: {
        citations: ['1907_EC_c5'],
        unknown_citations: opts.unknownCitations ?? [],
        has_citation: true,
        fabricated_titles: [],
        title_year_mismatches: [],
        passed: (opts.unknownCitations ?? []).length === 0,
      },
      faithfulness: { score: 1, model: 'judge', claims, segments: opts.segments ?? [] },
      should_auto_expand: true,
    }
  }

  // Renders AnswerCard at /c/1, with Screen 4's real route target next to
  // it, so a click can be asserted to actually land on the right chunk —
  // not just that an <a> with a plausible-looking href exists.
  function renderAtConversation(
    answer: string,
    evaluation: EvaluateResponse | null,
    chunkIds: string[] | null = ['1907_EC_c5', '1888_EDIC_c1'],
  ) {
    function ChunkDetailStub() {
      const params = useParams()
      return <div data-testid="screen4">{`${params.conversationId}/${params.turnId}/${params.chunkId}`}</div>
    }
    return render(
      <MemoryRouter initialEntries={['/c/1']}>
        <Routes>
          <Route
            path="/c/:conversationId"
            element={
              <AnswerCard
                answer={answer}
                evaluation={evaluation}
                evaluationStatus={evaluation ? 'done' : 'idle'}
                revealed={true}
                onReveal={() => {}}
                conversationId={1}
                turnId={2}
                chunkIds={chunkIds}
              />
            }
          />
          <Route path="/c/:conversationId/turn/:turnId/chunk/:chunkId" element={<ChunkDetailStub />} />
        </Routes>
      </MemoryRouter>,
    )
  }

  it('renders a citation present in the generation chunk set as a link, brackets dropped', () => {
    renderAtConversation('Une affirmation [1907_EC_c5].', evaluationWith())
    const link = screen.getByTestId('citation-link')
    expect(link.tagName).toBe('A')
    // Regression: the link's text content is the bare chunk_id, exactly as
    // written — never reformatted to the work+year+paragraph citation
    // format used elsewhere (lib/citation.ts's formatCitation).
    expect(link.textContent).toBe('1907_EC_c5')
    expect(screen.getByTestId('answer-content').textContent).toBe('Une affirmation 1907_EC_c5.')
  })

  it('links citations right after generation, before any evaluation', () => {
    renderAtConversation('Une affirmation [1907_EC_c5].', null)
    expect(screen.getByTestId('citation-link').textContent).toBe('1907_EC_c5')
  })

  it('does not link anything when the generation chunk ids are unknown', () => {
    renderAtConversation('Une affirmation [1907_EC_c5].', null, null)
    expect(screen.queryByTestId('citation-link')).not.toBeInTheDocument()
    expect(screen.getByTestId('answer-content').textContent).toBe('Une affirmation [1907_EC_c5].')
  })

  // Blue rather than red: red marks unsupported claims
  // (SEGMENT_STYLES.unsupported), so a red pill read as a warning.
  it('styles the link as a blue pill, not plain underlined text', () => {
    renderAtConversation('Une affirmation [1907_EC_c5].', evaluationWith())
    const link = screen.getByTestId('citation-link')
    expect(link.className).toContain('rounded-full')
    expect(link).toHaveStyle({ background: 'var(--blue-bg)', color: 'var(--blue)' })
  })

  it('navigates to Screen 4 with the correct chunk focused on click', async () => {
    const user = userEvent.setup()
    renderAtConversation('Une affirmation [1907_EC_c5].', evaluationWith())
    await user.click(screen.getByTestId('citation-link'))
    expect(await screen.findByTestId('screen4')).toHaveTextContent('1/2/1907_EC_c5')
  })

  it('does not link a citation outside the generation chunk set — existing flag treatment only', () => {
    renderAtConversation('Une affirmation [9999_XX_c1].', evaluationWith({ unknownCitations: ['9999_XX_c1'] }))
    expect(screen.queryByTestId('citation-link')).not.toBeInTheDocument()
    expect(screen.getByTestId('answer-content').textContent).toBe('Une affirmation [9999_XX_c1].')
    expect(
      screen.getByText('La citation [9999_XX_c1] ne correspond à aucun passage fourni.'),
    ).toBeInTheDocument()
  })

  it('renders correctly as both bold and a link when the citation sits inside a bolded phrase', () => {
    renderAtConversation('**Une affirmation [1907_EC_c5]** notable.', evaluationWith())
    const strong = screen.getByTestId('answer-content').querySelector('strong')
    expect(strong).not.toBeNull()
    const link = strong!.querySelector('a')
    expect(link?.textContent).toBe('1907_EC_c5')
    expect(strong!.textContent).toBe('Une affirmation 1907_EC_c5')
  })

  it('renders the citation link inside a colored sentence, and clicking it navigates without opening the popover', async () => {
    const user = userEvent.setup()
    const answer = 'Le texte affirme une chose surprenante [1907_EC_c5], à vérifier.'
    renderAtConversation(
      answer,
      evaluationWith({
        claims: [{ statement: 'x', supported: false, reason: 'non étayé', segment_id: 0 }],
        segments: [{ id: 0, text: answer, start: 0, end: answer.length }],
      }),
    )
    const runs = screen.getByTestId('answer-content').querySelectorAll('[data-segment-id="0"]')
    const link = Array.from(runs)
      .map((r) => r.querySelector('a'))
      .find(Boolean)
    expect(link!.textContent).toBe('1907_EC_c5')
    // Sentence and link compose: the sentence's runs still cover the whole
    // text (minus the dropped brackets), the link nests inside one of them.
    expect(Array.from(runs, (r) => r.textContent).join('')).toBe(
      'Le texte affirme une chose surprenante 1907_EC_c5, à vérifier.',
    )
    await user.click(link!)
    expect(screen.queryByTestId('segment-popover')).not.toBeInTheDocument()
    expect(await screen.findByTestId('screen4')).toHaveTextContent('1/2/1907_EC_c5')
  })

  it('renders a parenthesized citation with its parentheses unbreakably attached to the pill', () => {
    renderAtConversation('Un registre ([1907_EC_c5]). Suite.', null)
    const link = screen.getByTestId('citation-link')
    const glued = link.parentElement!
    expect(glued.tagName).toBe('SPAN')
    expect(glued.className).toBe('whitespace-nowrap')
    expect(glued.textContent).toBe('(1907_EC_c5).')
  })

  it('links each known chunk_id independently within a multi-id bracket', () => {
    renderAtConversation(
      'Plusieurs passages convergent [1888_EDIC_c1, 1934_PM_c23].',
      evaluationWith({ unknownCitations: ['1934_PM_c23'] }),
    )
    const links = screen.getAllByTestId('citation-link')
    expect(links).toHaveLength(1)
    expect(links[0].textContent).toBe('1888_EDIC_c1')
    expect(screen.getByTestId('answer-content').textContent).toBe(
      'Plusieurs passages convergent 1888_EDIC_c1 [1934_PM_c23].',
    )
  })
})

// "Vérifié" (StatusPill) only ever means "the check ran and completed" — it
// says nothing about the verdict, so a verified-but-still-collapsed card
// (should_auto_expand false, evaluationStatus 'done') read as contradictory/
// buggy without an explanation (user report, fix/answer-verification): the
// badge says done, the content is still hidden behind "Lire quand même".
// `collapseReason` names the actual reason: a structural flag (Layer 1) or
// an unsupported claim (Layer 2) — the only two things that can make
// should_auto_expand false (src/generation/guardrail.py). Retrieval
// confidence used to be a third gate, inferred here by elimination when
// neither of the other two fired, but no longer gates should_auto_expand
// at all (`fix/answer-verification`'s "Dropped: retrieval confidence as an
// auto-expand gate", docs/legacy/anti_hallucination_guardrails.md) — the "neither
// flag fired" case can no longer happen for a real API response, but
// `evaluation` is still a plain prop, so the component doesn't assume that
// invariant and simply shows no reason for a combination it can't explain
// (see the last test below).
describe('AnswerCard collapse reason', () => {
  function evaluation(overrides: {
    fabricatedTitles?: string[]
    titleYearMismatches?: EvaluateResponse['structural']['title_year_mismatches']
    claims?: EvaluateResponse['faithfulness']['claims']
  }): EvaluateResponse {
    return {
      structural: {
        citations: [],
        unknown_citations: [],
        has_citation: true,
        fabricated_titles: overrides.fabricatedTitles ?? [],
        title_year_mismatches: overrides.titleYearMismatches ?? [],
        passed: true,
      },
      faithfulness: { score: 1, model: 'judge', claims: overrides.claims ?? [], segments: [] },
      should_auto_expand: false,
    }
  }

  it('shows no reason for a should_auto_expand: false evaluation with neither flag fired (not a real API shape, defensive only)', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={evaluation({})}
        evaluationStatus="done"
        revealed={false}
        onReveal={() => {}}
      />,
    )
    expect(screen.queryByTestId('collapse-reason')).not.toBeInTheDocument()
  })

  it('names the unsupported claim when Layer 2 flagged one, even with no structural flag', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={evaluation({
          claims: [{ statement: 'A', supported: false, reason: 'non étayé', segment_id: null }],
        })}
        evaluationStatus="done"
        revealed={false}
        onReveal={() => {}}
      />,
    )
    expect(screen.getByTestId('collapse-reason').textContent).toMatch(/sources citées/i)
  })

  it('names the structural flag when Layer 1 fired, even with every claim supported', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={evaluation({
          fabricatedTitles: ['Le comique de caractère'],
          claims: [{ statement: 'A', supported: true, reason: 'ok', segment_id: null }],
        })}
        evaluationStatus="done"
        revealed={false}
        onReveal={() => {}}
      />,
    )
    expect(screen.getByTestId('collapse-reason').textContent).toMatch(/titre ou une date/i)
  })

  it('prefers the structural reason when both a structural and a faithfulness flag fired', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={evaluation({
          fabricatedTitles: ['Le comique de caractère'],
          claims: [{ statement: 'A', supported: false, reason: 'non étayé', segment_id: null }],
        })}
        evaluationStatus="done"
        revealed={false}
        onReveal={() => {}}
      />,
    )
    expect(screen.getByTestId('collapse-reason').textContent).toMatch(/titre ou une date/i)
  })

  it('does not render once expanded — the reason only makes sense next to the veil', () => {
    render(
      <AnswerCard
        answer="Une réponse."
        evaluation={evaluation({})}
        evaluationStatus="done"
        revealed={true}
        onReveal={() => {}}
      />,
    )
    expect(screen.queryByTestId('collapse-reason')).not.toBeInTheDocument()
  })

  it('does not render before evaluation has actually completed (idle/pending/error)', () => {
    for (const status of ['idle', 'pending', 'error'] as const) {
      const { unmount } = render(
        <AnswerCard
          answer="Une réponse."
          evaluation={null}
          evaluationStatus={status}
          revealed={false}
          onReveal={() => {}}
        />,
      )
      expect(screen.queryByTestId('collapse-reason')).not.toBeInTheDocument()
      unmount()
    }
  })
})

// Clicking a colored sentence opens the detail of its check: every claim
// drawn from it, marked supported / unsupported / not evaluated, each
// disclosing the judge's reason on click (components/SegmentPopover.tsx).
describe('AnswerCard segment popover', () => {
  const answer = 'Bergson oppose la durée au temps. Voici la suite. Il juge ce temps spatial.'
  const evaluation = evaluationWithSegments(answer, [
    {
      text: 'Bergson oppose la durée au temps.',
      claims: [
        { statement: 'Bergson oppose la durée au temps.', supported: true, reason: 'Dit au chunk 1.' },
        { statement: 'Bergson invente la durée en 1950.', supported: false, reason: 'Aucune date.' },
      ],
    },
    { text: 'Voici la suite.', claims: [] },
    {
      text: 'Il juge ce temps spatial.',
      claims: [{ statement: 'Bergson juge le temps spatial.', supported: true, reason: 'Dit au chunk 2.' }],
    },
  ])

  function renderCard(ev: EvaluateResponse = evaluation) {
    return render(
      <AnswerCard answer={answer} evaluation={ev} evaluationStatus="done" revealed={true} onReveal={() => {}} />,
    )
  }

  it('lists every claim of the clicked sentence with its status, reasons hidden until clicked', async () => {
    const user = userEvent.setup()
    renderCard()
    await user.click(screen.getByRole('button', { name: 'Passage contenant une affirmation non étayée' }))
    const popover = screen.getByTestId('segment-popover')
    const claims = within(popover).getAllByTestId('segment-claim')
    expect(claims).toHaveLength(2)
    expect(within(claims[0]).getByRole('img', { name: 'Affirmation étayée' })).toBeInTheDocument()
    expect(within(claims[1]).getByRole('img', { name: 'Affirmation non étayée' })).toBeInTheDocument()
    expect(within(popover).queryByTestId('segment-claim-reason')).not.toBeInTheDocument()

    await user.click(within(claims[1]).getByRole('button', { name: /Bergson invente la durée/ }))
    expect(within(claims[1]).getByTestId('segment-claim-reason')).toHaveTextContent(
      'Justification du juge : Aucune date.',
    )
    expect(within(claims[0]).queryByTestId('segment-claim-reason')).not.toBeInTheDocument()
  })

  it("shows a single claim's reason straight away", async () => {
    const user = userEvent.setup()
    renderCard()
    await user.click(screen.getByRole('button', { name: 'Passage étayé par les sources citées' }))
    expect(screen.getByTestId('segment-claim-reason')).toHaveTextContent('Dit au chunk 2.')
  })

  it('leaves a sentence with no claim uncolored and not clickable', () => {
    const { container } = renderCard()
    expect(container.querySelector('[data-segment-id="1"]')).toBeNull()
    expect(screen.getAllByRole('button', { name: /^Passage/ })).toHaveLength(2)
  })

  it('marks a not-evaluated claim, without a reason to disclose, and keeps its sentence from turning green', async () => {
    const user = userEvent.setup()
    const partial = evaluationWithSegments('Une phrase.', [
      {
        text: 'Une phrase.',
        claims: [
          { statement: 'A', supported: true, reason: 'ok' },
          { statement: 'B', supported: null, reason: null },
        ],
      },
    ])
    render(
      <AnswerCard answer="Une phrase." evaluation={partial} evaluationStatus="done" revealed={true} onReveal={() => {}} />,
    )
    await user.click(screen.getByRole('button', { name: 'Passage non entièrement vérifié' }))
    const unevaluated = screen.getAllByTestId('segment-claim')[1]
    expect(within(unevaluated).getByRole('img', { name: 'Affirmation non vérifiée' })).toBeInTheDocument()
    expect(within(unevaluated).getByText('Vérification impossible pour cette affirmation.')).toBeInTheDocument()
    expect(within(unevaluated).queryByRole('button')).not.toBeInTheDocument()
    expect(
      screen.queryByText('Réponse intégralement confirmée par les passages cités.'),
    ).not.toBeInTheDocument()
  })

  it('opens from the keyboard and closes on Escape, returning focus to the sentence', async () => {
    const user = userEvent.setup()
    renderCard()
    const sentence = screen.getByRole('button', { name: 'Passage contenant une affirmation non étayée' })
    sentence.focus()
    await user.keyboard('{Enter}')
    expect(screen.getByTestId('segment-popover')).toBeInTheDocument()
    expect(sentence).toHaveAttribute('aria-expanded', 'true')
    await user.keyboard('{Escape}')
    expect(screen.queryByTestId('segment-popover')).not.toBeInTheDocument()
    expect(sentence).toHaveFocus()
  })

  it('closes on a click outside, and toggles closed when the same sentence is clicked again', async () => {
    const user = userEvent.setup()
    renderCard()
    const sentence = screen.getByRole('button', { name: 'Passage contenant une affirmation non étayée' })
    await user.click(sentence)
    await user.click(document.body)
    expect(screen.queryByTestId('segment-popover')).not.toBeInTheDocument()
    await user.click(sentence)
    await user.click(sentence)
    expect(screen.queryByTestId('segment-popover')).not.toBeInTheDocument()
  })

  it('shows the color legend only when sentences are colored', () => {
    renderCard()
    expect(screen.getByText(/Cliquez sur un passage pour voir le détail/)).toBeInTheDocument()
  })

  it('names unevaluated claims as the collapse reason when nothing else fired', () => {
    const partial = evaluationWithSegments('Une phrase.', [
      { text: 'Une phrase.', claims: [{ statement: 'B', supported: null, reason: null }] },
    ])
    render(
      <AnswerCard answer="Une phrase." evaluation={partial} evaluationStatus="done" revealed={false} onReveal={() => {}} />,
    )
    expect(screen.getByTestId('collapse-reason')).toHaveTextContent('Certaines affirmations n’ont pas pu être vérifiées.')
  })
})
