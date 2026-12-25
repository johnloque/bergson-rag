import type { ReflectedQuestion } from './Reflection'

export const question = (more: Partial<ReflectedQuestion> = {}): ReflectedQuestion => ({
  id: 'q0', parent: null, text: 'Que montre le phare ?', type: null, counter: false, born: null, hypothesis: null,
  again: false, steps: [], found: [], conclusion: null, verdict: null, ...more,
})
