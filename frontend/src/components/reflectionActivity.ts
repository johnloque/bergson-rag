import { fr } from '../inquiry/model'
import { toolName } from '../inquiry/tools'
import { withReferences } from '../inquiry/references'
import type { ReflectionData } from './Reflection'

export const counted = (n: number, one: string, many: string) => `${n} ${n > 1 ? many : one}`

/** What the agent is at, for the line shown while the reflection is folded. */
export function activity({ questions, saying, passages }: ReflectionData): string {
  const open = questions.flatMap((q) => q.steps).filter((s) => !s.outcome)
  const last = open.at(-1)
  if (!last) return saying ? withReferences(passages, saying) : 'L’agent lit ce qu’il a trouvé et rédige la suite'
  const others = open.length > 1 ? ` (et ${counted(open.length - 1, 'autre', 'autres')})` : ''
  return `${toolName(last.tool)}${last.about && ` : ${fr(last.about)}`}${others}`
}
