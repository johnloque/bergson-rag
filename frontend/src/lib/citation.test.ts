import { describe, expect, it } from 'vitest'
import { formatCitation, paragraphLabel } from './citation'
import type { ChunkResult, PageRef } from '../api/types'

const EMPTY_PAGE: PageRef = { number: null, display: '' }

function chunk(overrides: Partial<ChunkResult>): ChunkResult {
  return {
    chunk_id: 'test_c1',
    work_id: '1907_EC',
    section_path: '',
    paragraph_ids: [],
    page_start: EMPTY_PAGE,
    page_end: EMPTY_PAGE,
    text: 'Texte.',
    score: 0.5,
    ...overrides,
  }
}

describe('formatCitation — non-anthology work', () => {
  it('formats as "{title} ({year}), section {s}, paragraphe {n}"', () => {
    const c = chunk({ work_id: '1907_EC', paragraph_ids: ['bergson_1907_EC_s1_p5'] })
    expect(formatCitation(c)).toBe("L'Évolution créatrice (1907), section 1, paragraphe 5")
  })
})

describe('formatCitation — anthology work, text-level data resolved', () => {
  it('formats as "{work} ({work_year}) — {text} ({text_year}), paragraphe {n}"', () => {
    // Section 6 of 1919_ES is "L'effort intellectuel" (1902, src/works.py's TEXTS).
    const c = chunk({ work_id: '1919_ES', paragraph_ids: ['bergson_1919_ES_s6_p8'] })
    expect(formatCitation(c)).toBe(
      "L'Énergie spirituelle (1919) — L'effort intellectuel (1902), paragraphe 8",
    )
  })

  it('resolves a different text for a paragraph in a different section of the same work', () => {
    // Section 1 is "La conscience et la vie" (1911).
    const c = chunk({ work_id: '1919_ES', paragraph_ids: ['bergson_1919_ES_s1_p10'] })
    expect(formatCitation(c)).toBe(
      "L'Énergie spirituelle (1919) — La conscience et la vie (1911), paragraphe 10",
    )
  })
})

describe('formatCitation — anthology work, no covering text', () => {
  it('falls back to the non-anthology format, with no text-level fields leaking in', () => {
    // No dated text is section 8 of 1919_ES.
    const c = chunk({ work_id: '1919_ES', paragraph_ids: ['bergson_1919_ES_s8_p1'] })
    const result = formatCitation(c)
    expect(result).toBe("L'Énergie spirituelle (1919), section 8, paragraphe 1")
    expect(result).not.toContain('—')
  })

  it('also falls back for front matter', () => {
    // 1934_PM's first text is section 2; section 1 is the foreword.
    const c = chunk({ work_id: '1934_PM', paragraph_ids: ['bergson_1934_PM_s1_p2'] })
    const result = formatCitation(c)
    expect(result).toBe('La Pensée et le Mouvant (1934), section 1, paragraphe 2')
    expect(result).not.toContain('—')
  })
})

describe('formatCitation — edge cases', () => {
  it('omits the paragraph clause entirely when paragraph_ids is empty', () => {
    const c = chunk({ work_id: '1907_EC', paragraph_ids: [] })
    expect(formatCitation(c)).toBe("L'Évolution créatrice (1907)")
  })

  it('omits it too for a legacy id with no section', () => {
    const c = chunk({ work_id: '1907_EC', paragraph_ids: ['1907_EC_p25'] })
    expect(formatCitation(c)).toBe("L'Évolution créatrice (1907)")
  })

  it('falls back to the bare work_id, no year, for a work_id outside the known 8', () => {
    const c = chunk({ work_id: 'UNKNOWN_WORK', paragraph_ids: ['bergson_UNKNOWN_WORK_s1_p1'] })
    expect(formatCitation(c)).toBe('UNKNOWN_WORK, section 1, paragraphe 1')
  })
})

describe('paragraphLabel', () => {
  it('names the section and the paragraph', () => {
    expect(paragraphLabel('bergson_1907_EC_s3_p15')).toBe('Section 3, paragraphe 15')
    expect(paragraphLabel('1907_EC_p25')).toBeNull()
  })
})
