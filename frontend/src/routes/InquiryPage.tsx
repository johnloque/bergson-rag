import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useQueries, useQuery } from '@tanstack/react-query'
import { Link, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { ApiError, api } from '../api/client'
import {
  InquiryAnswer, PassagePath, QuestionTree, Said, TermWindow, longRef, pathOf, type Analysis, type Inquiry,
  type OnOpen, type Target,
} from '../inquiry'

const DAY = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' })

/** Hosts the inquiry components: fetches, and keeps what is open in the address, so that the back
 *  button and a copied link both work. */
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
  const [params] = useSearchParams()
  const location = useLocation()
  const navigate = useNavigate()
  const passage = params.get('passage')
  const term = params.get('terme')
  const known = new Set(trace.questions.map((q) => q.id))
  const asked = (params.get('questions') ?? '').split(',').filter((q) => known.has(q))
  const state = (location.state ?? {}) as { depth?: number; reason?: string }
  const depth = state.depth ?? 0
  const selected: Target | null = passage && inquiry.passages[passage]
    ? { kind: 'passage', id: passage }
    : term
      ? { kind: 'term', term }
      : null

  const go = (next: Record<string, string>, more: object = {}) =>
    navigate({ search: new URLSearchParams(next).toString() }, { state: more })
  const open = (target: Target) => {
    if (target.kind === 'passage') go({ passage: target.id }, { depth: depth + 1 })
    else if (target.kind === 'term') go({ terme: target.term }, { depth: depth + 1 })
    else {
      // The tree stays visible beside the path of a passage, not under the window of a term
      const beside = selected?.kind === 'passage' && window.innerWidth >= 1100
      go(
        { ...(beside && { passage: selected.id }), questions: target.ids.join(',') },
        { depth: beside ? depth : 0, reason: target.reason },
      )
    }
  }
  const close = () => go({})

  const door = selected?.kind === 'passage' ? pathOf(inquiry, selected.id).door?.question : undefined
  const highlight = asked.length
    ? { ids: asked, reason: state.reason ?? (asked.length > 1 ? 'Questions choisies' : 'Branche de la question choisie') }
    : door
      ? { ids: [door], reason: 'Branche du passage choisi' }
      : null

  const text = useQuery({
    queryKey: ['trace', trace.trace_id, selected?.kind === 'passage' ? selected.id : null],
    queryFn: () => api.getTracePassage(trace.trace_id, (selected as { id: string }).id),
    enabled: false,
    staleTime: Infinity,
    retry: false,
  })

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
            reveal={asked.length ? location.key : null}
            onClear={close}
          />
        </article>
      </div>
      {selected && (
        <Panel
          title={selected.kind === 'passage' ? longRef(inquiry, selected.id) : `Autour de « ${selected.term} »`}
          wide={selected.kind === 'term'}
          onBack={depth > 1 ? () => navigate(-1) : undefined}
          onClose={close}
          key={selected.kind}
          shown={selected.kind === 'passage' ? selected.id : selected.term}
        >
          {selected.kind === 'passage' ? (
            <PassagePath
              key={selected.id}
              inquiry={inquiry}
              passage={selected.id}
              onOpen={open}
              text={text.data}
              textError={text.error && !text.isFetching ? 'Le texte de ce passage n’a pas pu être chargé.' : null}
              onRead={() => !text.data && text.refetch()}
            />
          ) : (
            <TermPanel key={selected.term} inquiry={inquiry} term={selected.term} onOpen={open} />
          )}
        </Panel>
      )}
    </div>
  )
}

/** Computes an analysis the trace does not hold, and only once the reader asks. */
function TermPanel({ inquiry, term, onOpen }: { inquiry: Inquiry; term: string; onOpen: OnOpen }) {
  const [asked, setAsked] = useState<Analysis[]>([])
  const results = useQueries({
    queries: asked.map((analysis) => ({
      queryKey: ['lexicon', analysis, term],
      queryFn: () => api.analyseTerm(analysis, term),
      staleTime: Infinity,
      retry: false,
    })),
  })
  const computed = Object.fromEntries(
    asked.map((analysis, i) => {
      const { data, isFetching } = results[i]
      return [analysis, data ?? (isFetching ? 'pending' : 'failed')]
    }),
  )
  const compute = (analysis: Analysis) => {
    const at = asked.indexOf(analysis)
    if (at < 0) setAsked([...asked, analysis])
    else void results[at].refetch()
  }
  return <TermWindow inquiry={inquiry} term={term} onOpen={onOpen} onCompute={compute} computed={computed} />
}

interface PanelProps {
  title: string
  wide: boolean
  shown: string
  onBack?: () => void
  onClose: () => void
  children: ReactNode
}

/** Beside the page for a passage, over it for a term, whose flow needs the width. */
function Panel({ title, wide, shown, onBack, onClose, children }: PanelProps) {
  const closeButton = useRef<HTMLButtonElement>(null)
  const box = useRef<HTMLElement>(null)
  const [opener] = useState(() => document.activeElement as HTMLElement | null)
  const close = useRef(onClose)
  useEffect(() => {
    close.current = onClose
  })
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && close.current()
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      if (opener?.isConnected) opener.focus({ preventScroll: true })
    }
  }, [opener])
  useEffect(() => {
    closeButton.current?.focus({ preventScroll: true })
    if (box.current) box.current.scrollTop = 0
  }, [shown])
  return (
    <>
      {wide && (
        <div className="panel-scrim fixed inset-0 z-[9]" onClick={onClose} data-testid="scrim" />
      )}
      <aside
        ref={box}
        role="dialog"
        aria-modal={wide}
        aria-labelledby="inquiry-panel"
        className={`panel ${wide ? 'is-over' : 'is-beside'}`}
      >
        <div className="panel-head">
          {onBack && (
            <button type="button" onClick={onBack} className="panel-button">
              Retour
            </button>
          )}
          <h3 id="inquiry-panel" className="font-display min-w-0 flex-1 text-[21px] leading-[1.2] font-semibold">
            {title}
          </h3>
          <button type="button" ref={closeButton} onClick={onClose} className="panel-button">
            Fermer
          </button>
        </div>
        {children}
      </aside>
    </>
  )
}
