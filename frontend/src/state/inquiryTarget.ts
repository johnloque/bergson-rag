import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import type { Target, TermView } from '../inquiry'

// What is open of an inquiry sits in the address, so that the back button and a copied link both work.
const OWN = ['enquete', 'passage', 'terme', 'analyse', 'questions']
const VIEWS: TermView[] = ['specificities', 'neighbours', 'uses', 'associations', 'types']

export interface Opened {
  /** The trace it is about, where the page shows several. */
  trace: string | null
  passage: string | null
  term: string | null
  /** The analysis of the term to show first. */
  view?: TermView
  /** Null when the tree is not asked for; empty when it is, without a question brought out. */
  questions: string[] | null
  reason?: string
  /** How many targets were opened one from the other. */
  depth: number
  /** Changes at each navigation. */
  key: string
}

export function useInquiryTarget() {
  const [params] = useSearchParams()
  const location = useLocation()
  const navigate = useNavigate()
  const state = (location.state ?? {}) as { depth?: number; reason?: string }
  const opened: Opened = {
    trace: params.get('enquete'),
    passage: params.get('passage'),
    term: params.get('terme'),
    view: VIEWS.find((v) => v === params.get('analyse')),
    questions: params.get('questions')?.split(',').filter(Boolean) ?? null,
    reason: state.reason,
    depth: state.depth ?? 0,
    key: location.key,
  }
  const go = (next: Record<string, string>, more: object = {}) => {
    const kept = [...params].filter(([name]) => !OWN.includes(name))
    navigate({ search: new URLSearchParams([...kept, ...Object.entries(next)]).toString() }, { state: more })
  }
  /** `beside` keeps a passage in view while its questions are shown elsewhere on the page. */
  const open = (target: Target, { trace, beside }: { trace?: string; beside?: string } = {}) => {
    const of: Record<string, string> = trace ? { enquete: trace } : {}
    const depth = opened.depth + 1
    if (target.kind === 'passage') go({ ...of, passage: target.id }, { depth })
    else if (target.kind === 'term') go({ ...of, terme: target.term, ...(target.view && { analyse: target.view }) }, { depth })
    else
      go(
        { ...of, ...(beside && { passage: beside }), questions: target.ids.join(',') },
        { depth: beside ? opened.depth : trace ? depth : 0, reason: target.reason },
      )
  }
  return { opened, open, close: () => go({}), back: opened.depth > 1 ? () => navigate(-1) : undefined }
}

export const reasonOf = (ids: string[], reason?: string) =>
  reason ?? (ids.length > 1 ? 'Questions choisies' : 'Branche de la question choisie')
