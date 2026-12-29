import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, type ReactNode } from 'react'
import { api } from '../api/client'
import type { Bounds, CommentState, FiguresComment, Section } from '../api/types'
import { modelName, problemIn, problemText } from '../components/agentRun'
import { dollars } from './figures'

const Written = createContext<FiguresComment | null>(null)
const WHEN = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long', timeStyle: 'short' })
// Those of the chat speak of an inquiry
const PROBLEMS: Record<string, string> = {
  budget: 'Le budget prévu pour un commentaire est atteint.',
  time: 'Claude n’a pas répondu à temps.',
  failed: 'Claude n’a pas pu écrire ce commentaire.',
}

/** Around the sections: the button that has Claude comment on them, and what it wrote. `figures`
 * changes with the figures, and a comment goes with those it was written from. */
export function Commented({ bounds, figures, children }: { bounds: Bounds; figures: number; children: ReactNode }) {
  const queryKey = ['monitoring-comment', bounds.since, bounds.until, figures]
  const queries = useQueryClient()
  const { data } = useQuery({
    queryKey,
    queryFn: () => api.getComment(bounds),
    retry: false,
    // The same period read again: what was written stays until the server says otherwise
    placeholderData: (before, query) => (query?.queryKey[1] === bounds.since && query?.queryKey[2] === bounds.until ? before : undefined),
  })
  const ask = useMutation({
    mutationFn: () => api.askComment(bounds),
    onSuccess: (written: CommentState) => queries.setQueryData(queryKey, written),
  })
  const comment = data?.comment ?? null
  const code = problemIn(ask.error)
  return (
    <Written value={comment}>
      {comment ? (
        <p className="inq-small">
          Les commentaires sur fond bleu sont de Claude ({modelName(comment.model)}), écrits le {WHEN.format(new Date(comment.at))} à partir de ces seuls chiffres{comment.cost !== null && <>, pour {dollars(comment.cost)} selon Claude Code</>}. Il peut se tromper : les chiffres font foi.
        </p>
      ) : data?.problem === null && (
        <div className="ask-comment">
          <button type="button" className="inq-action" disabled={ask.isPending} onClick={() => ask.mutate()}>
            {ask.isPending ? 'Claude lit les chiffres…' : 'Commenter ces chiffres'}
          </button>
          <p className="inq-small">
            Claude écrit quelques phrases par section. Il reçoit les chiffres de cette page, jamais vos questions ni ses réponses. Cela utilise votre compte Claude.
          </p>
          {ask.isPending && <p role="status" className="sr-only">Claude lit les chiffres.</p>}
          {ask.isError && <p role="alert" className="suivi-warn">{(code && PROBLEMS[code]) || problemText(code) || PROBLEMS.failed}</p>}
        </div>
      )}
      {children}
    </Written>
  )
}

/** What Claude says of one section, if it said something. */
export function Said({ of }: { of: Section }) {
  const text = useContext(Written)?.sections[of]
  return text ? <p className="said"><b>Claude</b> {text}</p> : null
}
