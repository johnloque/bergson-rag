import type { References } from '../inquiry/references'
import type { ReflectedQuestion } from './Reflection'

const ref = (work_title: string, work_year: number, pages: string | null) => ({
  work_id: `${work_year}`, work_title, work_year, text_title: null, text_year: null, pages,
})
export const PASSAGES: References = {
  fable_1900_PHA_s1_p1: ref('Les Phares', 1900, '3'),
  fable_1900_PHA_s1_p2: ref('Les Phares', 1900, '4-5'),
  fable_1910_NAV_s1_p1: ref('Navires', 1910, null),
}

export const question = (more: Partial<ReflectedQuestion> = {}): ReflectedQuestion => ({
  id: 'q0', parent: null, text: 'Que montre le phare ?', type: null, counter: false, born: null, hypothesis: null,
  again: false, steps: [], found: [], conclusion: null, verdict: null, ...more,
})
