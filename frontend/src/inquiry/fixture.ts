// An invented inquiry for the tests: no passage of the corpus, no real trace.
import type { Inquiry } from './types'

export const LIGHT = 'fable_1900_LUM_s1_p1'
export const SEA = 'fable_1900_LUM_s1_p2'
export const BOAT = 'fable_1910_NAV_s2_p4'
export const FOG = 'fable_1910_NAV_s2_p5'

const ref = (work_title: string, work_year: number, pages: string | null) => ({
  work_id: `${work_year}`, work_title, work_year, text_title: null, text_year: null, pages,
})

/** Everything recorded: verdicts, final page, a word declared, another noticed, a lead opened. */
export function inquiry(): Inquiry {
  return {
    trace: {
      trace_id: 't-20260101-00000001',
      format: 2,
      question: 'Que montre le phare ?',
      agent: 'essai',
      created: '2026-01-01T10:00:00+00:00',
      questions: [
        { id: 'q0', parent: null, kind: 'question', text: 'Que montre le phare ?', hypothesis: 'La côte.' },
        { id: 'q1', parent: 'q0', kind: 'question', type: 2, text: 'Éclaire-t-il la mer ?', hypothesis: 'Oui.' },
        { id: 'q2', parent: 'q0', kind: 'counter_check', text: 'Et par temps de brume ?', hypothesis: 'Rien.' },
        { id: 'q3', parent: 'q1', kind: 'question', type: 2, work: '1900_LUM', text: 'Qui le voit ?' },
        { id: 'q4', parent: 'q0', kind: 'question', type: 2, text: 'Que sait-on des navires ?' },
      ],
      calls: [
        {
          id: 'c1', question: 'q0', tool: 'lexical_field', arguments: { terms: ['phare'], mode: 'concept' },
          returned: [], leads: [], looking_for: 'ce qui entoure le phare',
          result: {
            mode: 'concept', passages: 12, found: 9,
            alone: [
              { word: 'lampe', total: 40, inside: 9, expected: 2.5, passages: 7, z: 8 },
              { word: 'navire', total: 90, inside: 20, expected: 12, passages: 2, z: 4 },
            ],
            expressions: [{ word: 'gardien de phare', total: 6, inside: 5, expected: 0.4, passages: 4, z: 9 }],
          },
        },
        {
          id: 'c2', question: 'q1', tool: 'uses_by_work', arguments: { term: 'phare' }, returned: [], leads: [SEA],
          result: {
            occurrences: 30, passages: 12, absent_from: ['1910_NAV'],
            works: [{
              work_id: '1900_LUM', occurrences: 30, per_10000_words: 4.2, passages: 12,
              leads: [{ passage_id: SEA, occurrences: 3, extract: 'le phare tourne vers la mer' }],
            }],
          },
        },
        {
          id: 'c3', question: 'q1', tool: 'search', arguments: { query: 'lampes du gardien, portée', work_ids: null },
          returned: [BOAT, LIGHT], from_words: [{ word: 'gardien de phare', call: 'c1' }],
        },
        { id: 'c4', question: 'q3', tool: 'read_span', arguments: { passage_id: SEA, start_word: 0 }, returned: [SEA] },
        { id: 'c5', question: 'q2', tool: 'search', arguments: { query: 'navire dans la brume', work_ids: ['1910_NAV'] }, returned: [FOG, BOAT] },
      ],
      relations: [
        {
          id: 'r1', relation: 'affinite', mode: 'opposition', from: { words: 'la mer' }, to: { words: 'le port' },
          passage: LIGHT, quote: 'la mer, et non le port', question: 'q1',
        },
      ],
      moves: [
        {
          id: 'm1', kind: 'astonishment', question: 'q1', note: 'Note générale.', rests_on: ['r1'],
          verdicts: [
            { question: 'q1', verdict: 'confirmed', note: 'La mer, pas le port.', rests_on: ['r1'] },
            { question: 'q2', verdict: 'open', note: 'Encore obscur.' },
          ],
        },
        { id: 'm2', kind: 'answers', question: 'q1', note: 'Première réponse.', rests_on: ['m1'] },
        { id: 'm3', kind: 'raises', note: 'Il faut quelqu’un pour voir.', creates: 'q3', rests_on: ['m1'] },
        { id: 'm4', kind: 'answers', question: 'q1', note: 'Il éclaire la mer.', rests_on: ['m1'] },
        { id: 'm5', kind: 'sets_aside', note: 'Parle du moteur.', passages: [BOAT] },
        {
          id: 'm6', kind: 'astonishment', question: 'q2', note: 'La brume cache tout.',
          rests_on: [{ passage: FOG, quote: 'on ne voit rien' }],
          verdicts: [{ question: 'q2', verdict: 'refuted' }],
        },
        { id: 'm8', kind: 'raises', note: 'Les navires n’en parlent pas.', creates: 'q4', rests_on: [{ call: 'c2', work: '1910_NAV' }] },
        { id: 'm7', kind: 'answers', question: 'q0', note: 'La mer, à qui la regarde.', rests_on: ['m4'] },
      ],
      stop: { reason: 'natural', note: 'Fini.' },
      answer: {
        passages: [LIGHT, SEA],
        parts: [
          {
            text: `**La portée.** Le phare éclaire « la mer, et non le port » [${LIGHT}]. Les *phares* se taisent. Il tourne [${SEA}].`,
            rests_on: ['m4'],
          },
          { text: 'Le reste est de moi.' },
        ],
        citations: [
          { part: 0, passage: LIGHT, quote: 'la mer, et non le port' },
          { part: 0, passage: SEA },
        ],
      },
    },
    computed: {
      state: 'answered',
      statuses: { q0: 'resolved', q1: 'resolved', q2: 'open', q3: 'open', q4: 'open' },
      verdicts: { q1: { verdict: 'confirmed', move: 'm1' }, q2: { verdict: 'refuted', move: 'm6' } },
      answers: { q0: 'm7', q1: 'm4' },
      words_taken_up: {
        c3: { source: 'recorded', words: [{ word: 'lampe', call: 'c1', as: 'lampes' }] },
        c5: { source: 'recomputed', words: [{ word: 'navire', call: 'c1' }] },
      },
      terms_said_again: {},
      leads_opened: { c4: ['c2'] },
      starts: {
        q3: {
          note: 'Il faut quelqu’un pour voir.', shared: [],
          points: [{ kind: 'conclusion', move: 'm1', of: 'astonishment', question: 'q1', note: 'Note générale.', on: [] }],
        },
        q4: {
          note: 'Les navires n’en parlent pas.', shared: ['q3'],
          points: [{ kind: 'result', call: 'c2', work: '1910_NAV', tool: 'uses_by_work', terms: ['phare'], count: 0, total: 30 }],
        },
      },
      near_copies: { c5: FOG },
      terms: [{ term: 'phare', calls: ['c1', 'c2'], forms: ['phares', 'phare'] }],
    },
    passages: {
      [LIGHT]: ref('Lumières', 1900, '3'),
      [SEA]: ref('Lumières', 1900, '4-5'),
      [BOAT]: ref('Navires', 1910, '12'),
      [FOG]: ref('Navires', 1910, null),
    },
    works: { '1900_LUM': 'Lumières', '1910_NAV': 'Navires' },
    passages_available: true,
  }
}

/** The same before format 2: nothing of what the lexical tools answered, no verdict, no final page. */
export function olderInquiry(): Inquiry {
  const old = inquiry()
  delete old.trace.format
  delete old.trace.answer
  for (const c of old.trace.calls) {
    delete c.result
    delete c.from_words
    delete c.looking_for
  }
  for (const m of old.trace.moves) delete m.verdicts
  for (const q of old.trace.questions) {
    q.expects = q.hypothesis
    delete q.hypothesis
  }
  old.computed = {
    ...old.computed, state: 'closed', starts: {}, near_copies: {}, verdicts: {}, words_taken_up: {},
    terms: [{ term: 'phare', calls: ['c1', 'c2'], forms: [] }],
  }
  return old
}
