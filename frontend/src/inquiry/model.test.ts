import { describe, expect, it } from 'vitest'
import { BOAT, FOG, LIGHT, SEA, inquiry, olderInquiry } from './fixture'
import { linked, readLink } from './markup'
import { connected, flowOf, fr, nodesOf, pathOf, sentencesCiting, wordsTaken } from './model'
import { refText, withReferences } from './references'

describe('path of a passage', () => {
  it('goes from the call that serves the same question up to the answer', () => {
    const path = pathOf(inquiry(), LIGHT)
    expect(path.door?.id).toBe('c3')
    expect(path.steps.map((s) => s.id)).toEqual(['r1', 'm1', 'm4', 'm7'])
    expect(path.reaches).toBe(true)
    expect(path.steps[0].note).toBe('Opposition : « la mer » et « le port »')
    expect(path.steps[1].note).toBe('La mer, pas le port.') // the verdict that rests on r1
    expect(path.parts).toEqual([{ part: 0, supported: true }])
  })

  it('says so when nothing was kept, or when it does not reach the answer', () => {
    expect(pathOf(inquiry(), SEA)).toMatchObject({ steps: [], use: null, setAside: [] })
    expect(pathOf(inquiry(), FOG)).toMatchObject({ reaches: false, use: { node: 'm6' } })
    expect(pathOf(inquiry(), BOAT).setAside).toEqual([{ note: 'Parle du moteur.', on: [BOAT] }])
    expect(pathOf(inquiry(), BOAT).otherDoors.map((c) => c.id)).toEqual(['c5'])
  })

  it('does not loop on moves that rest on each other', () => {
    const data = inquiry()
    data.trace.moves.find((m) => m.id === 'm1')!.rests_on = ['r1', 'm4']
    delete data.computed.answers.q0
    expect(pathOf(data, LIGHT).steps.length).toBeGreaterThan(0)
  })
})

describe('words taken up', () => {
  it('tells the agent’s word from the server’s', () => {
    const data = inquiry()
    expect(wordsTaken(data, data.trace.calls[2]).map((w) => [w.word, w.source])).toEqual([
      ['gardien de phare', 'declared'],
      ['lampe', 'recorded'],
    ])
  })

  it('keeps the expression, not its words, when one call gave them all', () => {
    const data = inquiry()
    data.computed.words_taken_up.c5.words = ['brume', 'dans la brume', 'navire'].map((word) => ({ word, call: 'c1' }))
    expect(wordsTaken(data, data.trace.calls[4]).map((w) => w.word)).toEqual(['dans la brume', 'navire'])
  })
})

describe('flow of a term', () => {
  const rowsOf = (data = inquiry()) => Object.fromEntries(flowOf(data, 'phare').rows.map((r) => [r.id, r]))
  const kinds = (id: string) => Object.fromEntries(rowsOf()[id].edges.map((e) => [`${e.from}>${e.to}`, e.kind]))

  it('marks each link by what vouches for it', () => {
    expect(kinds('c3')).toEqual({
      'word:gardien de phare>question': 'declared',
      'word:lampe>question': 'noted',
      'question>call': 'recorded',
      [`call>passage:${LIGHT}`]: 'recorded',
      [`passage:${LIGHT}>finding:m1:q1`]: 'recorded',
    })
    expect(kinds('c4')['lead>question']).toBe('noted')
    expect(kinds('q3')).toEqual({ [`lead:${SEA}>question`]: 'declared' })
  })

  it('sets apart, last, the calls that brought nothing cited, with what became of it', () => {
    const { rows, recomputed } = flowOf(inquiry(), 'phare')
    expect(recomputed).toBe(true)
    expect(rows.map((r) => [r.id, r.aside])).toEqual([['c3', false], ['c4', false], ['q3', false], ['c5', true]])
    const last = rows.at(-1)!
    expect(nodesOf(last, 'passage').map((n) => [n.content.id, n.content.rank])).toEqual([[FOG, 1], [BOAT, 2]])
    expect(nodesOf(last, 'finding').map((n) => n.content.label)).toEqual(['Compte rendu', 'Mise à l’écart'])
  })

  it('shows of a call only the passages cited, with their rank among all', () => {
    expect(nodesOf(rowsOf().c3, 'passage').map((n) => n.content)).toEqual([{ type: 'passage', id: LIGHT, rank: 2 }])
  })

  it('keeps the term asked apart from the words returned', () => {
    const data = inquiry()
    data.computed.terms_said_again = { c3: { source: 'recorded', terms: [{ term: 'phare', calls: ['c1'] }] } }
    const own = nodesOf(rowsOf(data).c3, 'word').map((n) => [n.content.word, !!n.content.own])
    expect(own).toEqual([['phare', true], ['gardien de phare', false], ['lampe', false]])
  })

  it('every link starts and ends on a node', () => {
    for (const data of [inquiry(), olderInquiry()])
      for (const row of flowOf(data, 'phare').rows) {
        const ids = new Set(row.nodes.map((n) => n.id))
        expect(row.edges.every((e) => ids.has(e.from) && ids.has(e.to))).toBe(true)
      }
  })

  it('claims no word without the answers of the tools, nor a passage uncited without the final page', () => {
    const { rows, known } = flowOf(olderInquiry(), 'phare')
    expect(known).toBe(false)
    expect(rows.some((r) => r.aside || nodesOf(r, 'word').length)).toBe(false)
    expect(nodesOf(rows[0], 'lead')[0].content.extract).toBeNull()
    expect(nodesOf(rows[0], 'passage').map((n) => n.content.id)).toEqual([SEA])
  })

  it('lights only the branch of a node, in its row', () => {
    const lit = connected(flowOf(inquiry(), 'phare').rows.at(-1)!, `passage:${FOG}`).nodes
    expect(lit.has('word:navire')).toBe(true)
    expect(lit.has('finding:m6:q2')).toBe(true)
    expect(lit.has(`passage:${BOAT}`)).toBe(false)
  })
})

describe('final page', () => {
  it('links quotes, references and terms, and leaves the words alone', () => {
    const data = inquiry()
    const { text } = data.trace.answer!.parts[0]
    const out = linked(data, 0, text)
    const links = [...out.matchAll(/\[([^\]]*)\]\((#[^)]*)\)/g)].map((m) => [m[1], readLink(m[2])?.kind, readLink(m[2])?.value])
    expect(links).toEqual([
      ['phare', 'term', 'phare'],
      ['«\u00a0la mer, et non le port\u00a0»', 'quote', LIGHT],
      [LIGHT, 'cite', LIGHT],
      ['phares', 'term', 'phare'],
      [SEA, 'cite', SEA],
    ])
    expect(out.replace(/\]\(#[^)]*\)/g, ']').replace(/\[(phares?|«[^\]]*»)\]/g, '$1')).toBe(fr(text))
  })

  it('does not take a word inside another, nor an unknown reference', () => {
    const data = inquiry()
    expect(linked(data, 1, 'Un phare-école [fable_1999_X_s1_p1].')).toBe('Un phare-école [fable_1999_X_s1_p1].')
  })

  it('finds the sentence that cites a passage', () => {
    expect(sentencesCiting(inquiry(), SEA).map((s) => s.text)).toEqual([`Il tourne [${SEA}].`])
    expect(sentencesCiting(inquiry(), LIGHT)).toHaveLength(1)
  })
})

describe('naming a passage', () => {
  const passages = {
    ...inquiry().passages,
    fable_1910_NAV_s1_p1: { ...inquiry().passages[BOAT], text_title: 'Le port', text_year: 1909 },
  }

  it('gives the work, the year, the page and the paragraph', () => {
    expect(withReferences(passages, `Vu en [${LIGHT}] et ${FOG}.`)).toBe(
      'Vu en Lumières, 1900, p.\u00a03, §\u00a01 et Navires, 1910, page inconnue, §\u00a05.',
    )
    expect(refText(passages, 'fable_1910_NAV_s1_p1', true)).toBe('« Le port » (1909), Navires, 1910, p.\u00a012, §\u00a01')
  })

  it('reads a short id that names one passage, and never guesses between two', () => {
    expect(withReferences(passages, 'Le moteur (s2_p4).')).toBe('Le moteur (Navires, 1910, p.\u00a012, §\u00a04).')
    expect(withReferences(passages, 'La mer (s1_p1).')).toBe('La mer (s1_p1).')
    expect(withReferences(passages, 'La mer (s1_p1).', [LIGHT])).toContain('Lumières, 1900')
    expect(withReferences(passages, 'La mer (s1_p1).', [LIGHT, 'fable_1910_NAV_s1_p1'])).toBe('La mer (s1_p1).')
    expect(withReferences(passages, 'Ailleurs (s9_p9).')).toBe('Ailleurs (s9_p9).')
  })
})
