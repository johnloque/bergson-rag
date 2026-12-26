// How a passage is named to the reader: its work, the year, the page, and the number of the paragraph, which starts
// again in each section and says nothing without the page (rule-form-of-a-passage-reference).
import type { PassageRef } from './types'

export type References = Record<string, PassageRef>

/** The parts of a reference; `text` is the dated text of a collection. Null for a passage not known. */
export function reference(passages: References, passage: string): { text: string; work: string; place: string } | null {
  const ref = passages[passage]
  if (!ref) return null
  return {
    text: ref.text_title ? `« ${ref.text_title} » (${ref.text_year}), ` : '',
    work: ref.work_title,
    place: [ref.work_year, ref.pages ? `p.\u00a0${ref.pages}` : 'page inconnue', `§\u00a0${passage.split('_p').at(-1)}`]
      .filter(Boolean)
      .join(', '),
  }
}

export function refText(passages: References, passage: string, long = false): string {
  const ref = reference(passages, passage)
  return ref ? `${long ? ref.text : ''}${ref.work}, ${ref.place}` : passage
}

// An id in full, alone or not between brackets, or what the agent shortens it to in its notes: s5_p22
const NAMED = /\[(\w+_\d{4}_\w+?_s\d+_p\d+)\]|(?<!\w)(\w+_\d{4}_\w+?_s\d+_p\d+|s\d+_p\d+)(?!\w)/g

/** The text cut at the passages it names. A short id that several works share is settled by `on`, the passages
 *  given as support beside the text; otherwise it stays as written, never guessed. */
export function cutAtPassages(passages: References, text: string, on: string[] = []): { said: string; passage?: string }[] {
  const out: { said: string; passage?: string }[] = []
  let at = 0
  for (const m of text.matchAll(NAMED)) {
    const id = m[1] ?? m[2]
    const passage = id.startsWith('s') && !(id in passages) ? only(passages, id, on) : id
    if (!passage || !(passage in passages)) continue
    out.push({ said: text.slice(at, m.index) }, { said: m[0], passage })
    at = m.index + m[0].length
  }
  return [...out, { said: text.slice(at) }].filter((p) => p.said)
}

function only(passages: References, short: string, on: string[]): string | undefined {
  const all = Object.keys(passages).filter((id) => id.endsWith(`_${short}`))
  const named = all.length > 1 ? all.filter((id) => on.includes(id)) : all
  return named.length === 1 ? named[0] : undefined
}

/** The same in plain text, where nothing can be drawn. */
export const withReferences = (passages: References, text: string, on?: string[]) =>
  cutAtPassages(passages, text, on).map((p) => (p.passage ? refText(passages, p.passage) : p.said)).join('')
