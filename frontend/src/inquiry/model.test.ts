import { describe, expect, it } from 'vitest'
import { BOAT, FOG, LIGHT, SEA, inquiry, olderInquiry } from './fixture'
import { layout } from './layout'
import { linked, readLink } from './markup'
import { connected, flowOf, fr, pathOf, sentencesCiting, wordsTaken } from './model'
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
  const kinds = (data = inquiry()) =>
    Object.fromEntries(flowOf(data, 'phare').edges.map((e) => [`${e.from}>${e.to}`, e.kind]))

  it('marks each link by what vouches for it', () => {
    expect(kinds()).toMatchObject({
      'word:false:gardien de phare>for:c3': 'declared',
      'word:false:lampe>for:c3': 'noted',
      'lead:c4>for:c4': 'noted',
      'word:true:navire>for:c5': 'noted',
      [`start-lead:q3:${SEA}>for:q3`]: 'declared',
      'query:c3>via:c3:fable_1900_LUM_s1_p1': 'recorded',
    })
  })

  it('sets apart what is not cited, with what became of it', () => {
    const { nodes, recomputed } = flowOf(inquiry(), 'phare')
    expect(recomputed).toBe(true)
    expect(nodes.filter((n) => n.aside && n.content.type === 'passages').map((n) => n.content)).toEqual([
      { type: 'passages', ids: [FOG], used: true },
      { type: 'passages', ids: [BOAT], used: false },
    ])
    expect(nodes.filter((n) => n.content.type === 'passage').map((n) => n.content)).toEqual([
      { type: 'passage', id: LIGHT },
      { type: 'passage', id: SEA },
    ])
  })

  it('every link starts and ends on a node', () => {
    for (const data of [inquiry(), olderInquiry()]) {
      const flow = flowOf(data, 'phare')
      const ids = new Set(flow.nodes.map((n) => n.id))
      expect(flow.edges.every((e) => ids.has(e.from) && ids.has(e.to))).toBe(true)
    }
  })

  it('claims no word without the answers of the tools', () => {
    const flow = flowOf(olderInquiry(), 'phare')
    expect(flow.nodes.some((n) => n.content.type === 'word')).toBe(false)
    expect(flow.nodes.find((n) => n.id === 'lead:c4')?.content).toMatchObject({ extract: null })
  })

  it('does not call a passage uncited when the final page is not recorded', () => {
    const { nodes } = flowOf(olderInquiry(), 'phare')
    expect(nodes.some((n) => n.aside)).toBe(false)
    expect(nodes.filter((n) => n.content.type === 'passages').map((n) => n.content)).toEqual([
      { type: 'passages', ids: [SEA], used: false },
    ])
  })

  it('lights only what is tied to a node', () => {
    const flow = flowOf(inquiry(), 'phare')
    const lit = connected(flow, 'query:c3').nodes
    expect(lit.has('word:false:lampe')).toBe(true)
    expect(lit.has('query:c5')).toBe(false)
  })

  it('lets no two boxes overlap', () => {
    const flow = flowOf(inquiry(), 'phare')
    const height = (id: string) => 30 + (id.length % 5) * 25
    const { top, bandTop, height: total } = layout(flow, height, 40)
    // a lead is wide: it fills columns 2 and 3
    const columns = (n: (typeof flow.nodes)[number]) => (n.content.type === 'lead' ? [2, 3] : [n.col])
    for (const a of flow.nodes) {
      expect(top[a.id] + height(a.id)).toBeLessThanOrEqual(total)
      if (a.aside) expect(top[a.id]).toBeGreaterThanOrEqual(bandTop! + 40)
      else expect(top[a.id] + height(a.id)).toBeLessThanOrEqual(bandTop!)
      for (const b of flow.nodes)
        if (a !== b && columns(a).some((c) => columns(b).includes(c)))
          expect(top[a.id] >= top[b.id] + height(b.id) || top[b.id] >= top[a.id] + height(a.id)).toBe(true)
    }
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
