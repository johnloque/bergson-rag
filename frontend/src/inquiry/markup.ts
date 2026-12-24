// Turns a paragraph of the final page into Markdown whose quotes, references and terms are links the
// answer component draws as buttons. Its words are never changed.
import { fr, key } from './model'
import type { Inquiry } from './types'

const TOKEN = /«[^«»]+»|“[^“”]+”|"[^"]+"|\[[^[\]]*\]/g
const PASSAGE = /\w+_\d{4}_\w+?_s\d+_p\d+/g

export const linkTo = (kind: 'quote' | 'cite' | 'term', value: string) =>
  `#${kind}:${encodeURIComponent(value).replace(/[()']/g, (c) => `%${c.charCodeAt(0).toString(16)}`)}`

export function readLink(href: string | undefined) {
  const found = /^#(quote|cite|term):(.+)$/.exec(href ?? '')
  return found ? { kind: found[1], value: decodeURIComponent(found[2]) } : null
}

const escaped = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/** The text cut at the terms the lexical tools were asked about. */
export function cutAtTerms(inquiry: Inquiry, text: string): { said: string; term?: string }[] {
  const out: { said: string; term?: string }[] = []
  let at = 0
  eachTerm(text, inquiry, (said, term, start) => {
    out.push({ said: text.slice(at, start) }, { said, term })
    at = start + said.length
    return said
  })
  return [...out, { said: text.slice(at) }].filter((p) => p.said)
}

const withTerms = (text: string, inquiry: Inquiry) =>
  eachTerm(text, inquiry, (said, term) => `[${said}](${linkTo('term', term)})`)

function eachTerm(text: string, inquiry: Inquiry, give: (said: string, term: string, at: number) => string): string {
  const forms = inquiry.computed.terms.flatMap((t) => t.forms.map((form) => ({ form, term: t.term })))
  if (!forms.length) return text
  forms.sort((a, b) => b.form.length - a.form.length)
  const pattern = forms.map((f) => escaped(f.form).replace(/'/g, "['’]").replace(/ /g, '\\s+')).join('|')
  return text.replace(
    new RegExp(`(?<![\\p{L}\\p{N}_-])(?:${pattern})(?![\\p{L}\\p{N}_-])`, 'giu'),
    (said: string, at: number) => {
      const found = forms.find((f) => f.form === key(said).replace(/\s+/g, ' '))
      return found ? give(said, found.term, at) : said
    },
  )
}

/** `part` is the paragraph `text` comes from, whole or in part. */
export function linked(inquiry: Inquiry, part: number, text: string, terms = true): string {
  const quotes = (inquiry.trace.answer?.citations ?? []).filter((c) => c.part === part && c.quote)
  const plain = (s: string) => (terms ? withTerms(s, inquiry) : s)
  let out = ''
  let at = 0
  for (const token of text.matchAll(TOKEN)) {
    out += plain(text.slice(at, token.index))
    at = token.index + token[0].length
    if (token[0].startsWith('[')) {
      const ids = token[0].match(PASSAGE)?.filter((id) => id in inquiry.passages) ?? []
      out += ids.length ? ids.map((id) => `[${id}](${linkTo('cite', id)})`).join(' ') : token[0]
      continue
    }
    const words = token[0].slice(1, -1).trim()
    const found = quotes.findIndex((c) => c.quote === words)
    out += found < 0 ? plain(token[0]) : `[${token[0]}](${linkTo('quote', quotes[found].passage)})`
    if (found >= 0 && quotes.filter((c) => c.quote === words).length > 1) quotes.splice(found, 1)
  }
  return fr(out + plain(text.slice(at)))
}
