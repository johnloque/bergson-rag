// The single citation display format for a retrieved chunk — used
// identically by the chunk rail, the position filmstrip and the detail
// card (components/ChunkRail.tsx, components/PositionFilmstrip.tsx,
// routes/ChunkDetail.tsx). One shared function rather than hand-rolled
// copies of the same format drifting apart.
//
// Mirrors src.works.resolve_paragraph_metadata (src/works.py) at display
// granularity — same manual-mirror convention lib/works.ts already uses
// for WORKS/TEXTS (no shared build step between the Python backend and
// this Vite frontend).
//
// Two shapes, depending on what resolveText below returns:
//  - non-anthology work (or an anthology chunk falling back to work-level
//    only — front matter, no covering individually-dated text):
//    "{work_title} ({work_year}), section {s}, paragraphe {n}"
//  - anthology work (1919_ES/1934_PM) resolving to a specific
//    individually-dated text, which is one whole section: "{work_title}
//    ({work_year}) — {text_title} ({text_year}), paragraphe {n}"
// Paragraphs are numbered within their section (src/ids.py).
//
// `chunk.paragraph_ids[0]` is used as the paragraph, not a
// min-max range over every element: src/ingestion/chunking.py's chunking
// scheme makes one chunk = one paragraph, so `paragraph_ids` always has
// exactly one element in the real corpus (verified by reading that
// module, not assumed). No paragraph-range formatting ("paragraphes {n}-{m}") is
// implemented, since no chunk in this project can ever span more than one
// paragraph to need it.

import { ANTHOLOGY_WORK_IDS, TEXTS, WORKS, type TextOption } from './works'

// The minimal shape formatCitation actually needs — `work_id` and
// `paragraph_ids[0]`, nothing else. `ChunkResult` (a real retrieved chunk)
// and `ChunkNeighborSummary` (a chunk resolved via GET
// /chunks/{chunk_id}/neighbors, Sprint 12 `feat/chunk-neighbor-expansion` —
// no `score`) both satisfy this structurally, so one function serves both
// without a conversion step at every call site.
export interface CitableChunk {
  work_id: string
  paragraph_ids: string[]
}

const WORKS_BY_ID = new Map(WORKS.map((w) => [w.id, w]))

// `bergson_1907_EC_s3_p15` -> section 3, paragraph 15 (src/ids.py).
const PASSAGE_ID_PATTERN = /_s(\d+)_p(\d+)$/

export interface PassagePosition {
  section: number
  paragraph: number
}

export function passagePosition(paragraphId: string | undefined): PassagePosition | null {
  if (!paragraphId) return null
  const match = paragraphId.match(PASSAGE_ID_PATTERN)
  return match ? { section: Number(match[1]), paragraph: Number(match[2]) } : null
}

// "Section 3, paragraphe 15", for the chunk cards.
export function paragraphLabel(paragraphId: string | undefined): string | null {
  const position = passagePosition(paragraphId)
  return position ? `Section ${position.section}, paragraphe ${position.paragraph}` : null
}

// Mirrors src.works.resolve_paragraph_metadata's text-level lookup: None
// (here, `undefined`) for a non-anthology work_id, front/back matter, or a
// section no dated text covers.
function resolveText(workId: string, section: number): TextOption | undefined {
  if (!ANTHOLOGY_WORK_IDS.includes(workId)) return undefined
  return (TEXTS[workId] ?? []).find((t) => t.section === section)
}

export function formatCitation(chunk: CitableChunk): string {
  const work = WORKS_BY_ID.get(chunk.work_id)
  const workTitle = work ? work.title : chunk.work_id || 'Œuvre inconnue'
  const workYearPart = work ? ` (${work.year})` : ''

  const position = passagePosition(chunk.paragraph_ids[0])
  if (position === null) return `${workTitle}${workYearPart}`

  const text = resolveText(chunk.work_id, position.section)
  if (text) {
    return `${workTitle}${workYearPart} — ${text.title} (${text.year}), paragraphe ${position.paragraph}`
  }
  return `${workTitle}${workYearPart}, section ${position.section}, paragraphe ${position.paragraph}`
}
