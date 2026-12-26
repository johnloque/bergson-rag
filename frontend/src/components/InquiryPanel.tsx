import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useQueries, useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import {
  MarkedText, PassagePath, QuestionTree, Reference, TermWindow, type Analysis, type Inquiry, type OnOpen, type References, type Target, type TermView,
} from '../inquiry'
import { reasonOf } from '../state/inquiryTarget'

interface InquiryPanelProps {
  inquiry: Inquiry
  /** What is open: a passage, a term, or the tree with the questions to bring out. */
  target: Target
  onOpen: OnOpen
  onClose: () => void
  onBack?: () => void
  /** Changes when the tree must come back to its question. */
  reveal?: string
}

/** The path of a passage, the window of a term or the question tree, opened from a page that shows an inquiry. */
export function InquiryPanel({ inquiry, target, onOpen, onClose, onBack, reveal }: InquiryPanelProps) {
  let title: ReactNode = 'L’arbre des questions'
  if (target.kind === 'passage') title = <Reference passages={inquiry.passages} passage={target.id} long />
  else if (target.kind === 'term') title = `Autour de « ${target.term} »`
  const shown = target.kind === 'passage' ? target.id : target.kind === 'term' ? target.term : target.ids.join()
  return (
    <Panel title={title} wide={target.kind === 'term'} onBack={onBack} onClose={onClose} key={target.kind} shown={shown}>
      {target.kind === 'passage' && <Passage key={target.id} inquiry={inquiry} passage={target.id} onOpen={onOpen} />}
      {target.kind === 'term' && <TermPanel key={`${target.term} ${target.view}`} inquiry={inquiry} term={target.term} view={target.view} onOpen={onOpen} />}
      {target.kind === 'questions' && (
        <QuestionTree
          inquiry={inquiry}
          onOpen={onOpen}
          highlight={target.ids.length ? { ids: target.ids, reason: reasonOf(target.ids, target.reason) } : null}
          reveal={target.ids.length ? reveal : null}
          onClear={() => onOpen({ kind: 'questions', ids: [] })}
        />
      )}
    </Panel>
  )
}

/** A passage cited outside of any inquiry: its text, since no trace tells its path. */
export function PassagePanel({ thread, passage, passages, onClose, onBack }: {
  thread: string
  passage: string
  passages: References
  onClose: () => void
  onBack?: () => void
}) {
  const { data, error } = useQuery({
    queryKey: ['chat', thread, 'passage', passage],
    queryFn: () => api.getThreadPassage(thread, passage),
    // A later answer may quote it again
    staleTime: 0,
    retry: false,
  })
  return (
    <Panel title={<Reference passages={passages} passage={passage} long />} wide={false} onBack={onBack} onClose={onClose} shown={passage}>
      <div className="inq inq-alone">
        {data ? <MarkedText text={data} /> : error ? <p role="alert">Le texte de ce passage n’a pas pu être chargé.</p> : <p className="inq-small">Chargement…</p>}
      </div>
    </Panel>
  )
}

/** Fetches the text of a passage once the reader unfolds it. */
function Passage({ inquiry, passage, onOpen }: { inquiry: Inquiry; passage: string; onOpen: OnOpen }) {
  const trace = inquiry.trace.trace_id
  const text = useQuery({
    queryKey: ['trace', trace, passage],
    queryFn: () => api.getTracePassage(trace, passage),
    enabled: false,
    staleTime: Infinity,
    retry: false,
  })
  return (
    <PassagePath
      inquiry={inquiry}
      passage={passage}
      onOpen={onOpen}
      text={text.data}
      textError={text.error && !text.isFetching ? 'Le texte de ce passage n’a pas pu être chargé.' : null}
      onRead={() => !text.data && text.refetch()}
    />
  )
}

/** Computes an analysis the trace does not hold, and only once the reader asks. */
function TermPanel({ inquiry, term, view, onOpen }: { inquiry: Inquiry; term: string; view?: TermView; onOpen: OnOpen }) {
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
  return <TermWindow inquiry={inquiry} term={term} view={view} onOpen={onOpen} onCompute={compute} computed={computed} />
}

interface PanelProps {
  title: ReactNode
  wide: boolean
  shown: string
  onBack?: () => void
  onClose: () => void
  children: ReactNode
}

/** Beside the page for a passage or the tree, over it for a term, whose flow needs the width. */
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
