import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { ApiError, api } from '../api/client'
import { InquiryPanel } from '../components/InquiryPanel'
import { InquiryAnswer, QuestionTree, Said, pathOf, type Inquiry, type Target } from '../inquiry'
import { reasonOf, useInquiryTarget } from '../state/inquiryTarget'

const DAY = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' })

/** Hosts the inquiry components: the answer, then the tree, and beside them what is opened. */
export function InquiryPage() {
  const { traceId = '' } = useParams()
  const { data, error, isPending } = useQuery({
    queryKey: ['trace', traceId],
    queryFn: () => api.getTrace(traceId),
    retry: (count, e) => !(e instanceof ApiError && e.status === 404) && count < 2,
  })
  if (isPending) return <p className="p-12 text-sm">Chargement…</p>
  if (error)
    return (
      <div className="p-12" role="alert">
        <p className="mb-2">
          {error instanceof ApiError && error.status === 404
            ? 'Cette enquête n’existe pas.'
            : 'L’enquête n’a pas pu être chargée. Vérifiez que l’API est lancée.'}
        </p>
        <Link to="/enquetes" className="underline" style={{ color: 'var(--accent)' }}>
          Toutes les enquêtes
        </Link>
      </div>
    )
  return <Loaded key={traceId} inquiry={data} />
}

function Loaded({ inquiry }: { inquiry: Inquiry }) {
  const { trace } = inquiry
  const { opened, open: openTarget, close, back } = useInquiryTarget()
  const { passage, term } = opened
  const known = new Set(trace.questions.map((q) => q.id))
  const asked = (opened.questions ?? []).filter((q) => known.has(q))
  const selected: Target | null =
    passage && inquiry.passages[passage] ? { kind: 'passage', id: passage } : term ? { kind: 'term', term } : null
  const open = (target: Target) =>
    // The tree stays visible beside the path of a passage, not under the window of a term
    openTarget(target, { beside: selected?.kind === 'passage' && window.innerWidth >= 1100 ? selected.id : undefined })

  const door = selected?.kind === 'passage' ? pathOf(inquiry, selected.id).door?.question : undefined
  const highlight = asked.length
    ? { ids: asked, reason: reasonOf(asked, opened.reason) }
    : door
      ? { ids: [door], reason: 'Branche du passage choisi' }
      : null

  return (
    <div className="flex min-h-full items-start">
      <div className="min-w-0 flex-1">
        <article className="mx-auto max-w-[780px] px-6 py-10 sm:px-10">
          <Link to="/enquetes" className="text-[14px] font-medium" style={{ color: 'var(--accent)' }}>
            Toutes les enquêtes
          </Link>
          <h1 className="font-display mt-6 mb-3 text-[34px] leading-[1.14] font-semibold text-pretty">
            <Said inquiry={inquiry} text={trace.question} onOpen={open} />
          </h1>
          <p className="mb-9 text-[14px]" style={{ color: 'var(--ink-2)' }}>
            Enquête menée{trace.agent && ` par ${trace.agent}`} le {DAY.format(new Date(trace.created))}
          </p>
          {!inquiry.passages_available && (
            <p role="alert" className="mb-6 rounded px-3 py-2 text-sm" style={{ background: 'var(--amber-bg)' }}>
              L’index des passages ne répond pas : les pages et les textes manquent, le reste de l’enquête est complet.
            </p>
          )}
          <InquiryAnswer inquiry={inquiry} onOpen={open} selected={selected} />
          <h2 className="font-display mt-16 mb-4 text-[24px] font-semibold">L’arbre des questions</h2>
          <QuestionTree
            inquiry={inquiry}
            onOpen={open}
            highlight={highlight}
            reveal={asked.length ? opened.key : null}
            onClear={close}
          />
        </article>
      </div>
      {selected && <InquiryPanel inquiry={inquiry} target={selected} onOpen={open} onClose={close} onBack={back} />}
    </div>
  )
}
