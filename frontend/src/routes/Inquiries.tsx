import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { TraceHeading } from '../api/types'
import { fr } from '../inquiry'

const DAY = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long', timeStyle: 'short' })

function Row({ trace }: { trace: TraceHeading }) {
  const facts = [
    DAY.format(new Date(trace.created)),
    trace.agent,
    `${trace.questions} ${trace.questions > 1 ? 'questions' : 'question'}`,
    `${trace.calls} ${trace.calls > 1 ? 'appels' : 'appel'}`,
    trace.state === 'closed' && 'page finale non enregistrée',
  ]
  return (
    <li>
      <Link to={`/enquetes/${trace.trace_id}`} className="-mx-4 block rounded-xl px-4 py-3.5 hover:bg-paper-2">
        <span className="font-display text-[18px] leading-snug font-medium">{fr(trace.question)}</span>
        <span className="mt-1.5 flex flex-wrap gap-x-5 text-[13.5px]" style={{ color: 'var(--ink-2)' }}>
          {facts.filter(Boolean).map((f) => (
            <span key={String(f)}>{f}</span>
          ))}
        </span>
      </Link>
    </li>
  )
}

export function Inquiries() {
  const { data, error, isPending } = useQuery({ queryKey: ['traces'], queryFn: api.listTraces })
  const finished = data?.traces.filter((t) => t.state !== 'unfinished') ?? []
  const unfinished = data?.traces.filter((t) => t.state === 'unfinished') ?? []
  return (
    <div className="mx-auto max-w-[780px] px-6 py-10 sm:px-10">
      <h1 className="font-display mb-2 text-[34px] font-semibold">Enquêtes</h1>
      <p className="mb-7 text-[15px]" style={{ color: 'var(--ink-2)' }}>
        Comment l’agent est arrivé à chaque réponse : ses questions, ses recherches, les passages lus.
      </p>
      {isPending && <p className="text-sm">Chargement…</p>}
      {error && <p role="alert">Les enquêtes n’ont pas pu être chargées. Vérifiez que l’API est lancée.</p>}
      {data && data.traces.length === 0 && <p>Aucune enquête enregistrée pour le moment.</p>}
      <ul>
        {finished.map((t) => (
          <Row key={t.trace_id} trace={t} />
        ))}
      </ul>
      {unfinished.length > 0 && (
        <details className="mt-8">
          <summary className="cursor-pointer text-sm" style={{ color: 'var(--ink-2)' }}>
            {unfinished.length > 1 ? `${unfinished.length} enquêtes inachevées` : 'Une enquête inachevée'}
          </summary>
          <ul className="mt-2">
            {unfinished.map((t) => (
              <Row key={t.trace_id} trace={t} />
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}
