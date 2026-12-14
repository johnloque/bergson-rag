// Distance display for a neighbor chunk (docs/legacy/ROADMAP.md, Sprint 12
// `feat/chunk-neighbor-expansion` refinement): "+1"/"-2"/etc. relative to
// whichever originally-retrieved chunk it's closest to, in the same work.
//
// Computed purely from `paragraph_ids`, not tracked through navigation —
// one chunk = one paragraph (src/ingestion/chunking.py, see
// lib/citation.ts's own comment), and paragraphs are numbered within their
// section; neighbors never cross a section edge (GET /chunks/{id}/neighbors),
// so the offset is the difference of paragraph numbers in the same section. No state needs
// threading through PositionFilmstrip's prev/next clicks or through
// state/turnUi.tsx's `neighbors` map to get this right.

import { passagePosition } from './citation'

export interface OffsetAnchorChunk {
  work_id: string
  paragraph_ids: string[]
}

// `null` when `chunk` or every same-section anchor lacks a parseable
// passage id, or when `anchors` has no chunk from the same section at
// all (a neighbor should never be reachable outside the anchors' work, but
// this stays a display-only fallback rather than a thrown error either
// way).
export function distanceFromNearestAnchor(
  chunk: OffsetAnchorChunk,
  anchors: OffsetAnchorChunk[],
): number | null {
  const position = passagePosition(chunk.paragraph_ids[0])
  if (position === null) return null
  let best: number | null = null
  for (const anchor of anchors) {
    if (anchor.work_id !== chunk.work_id) continue
    const anchorPosition = passagePosition(anchor.paragraph_ids[0])
    if (anchorPosition === null || anchorPosition.section !== position.section) continue
    const diff = position.paragraph - anchorPosition.paragraph
    if (best === null || Math.abs(diff) < Math.abs(best)) best = diff
  }
  return best
}

export function formatOffset(offset: number): string {
  return offset > 0 ? `+${offset}` : String(offset)
}
