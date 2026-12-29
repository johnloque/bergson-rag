import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { IconBook2, IconBooks, IconChartHistogram, IconPencil, IconPlus, IconTrash, type Icon } from '@tabler/icons-react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import type { ConversationSummaryOut } from '../api/types'
import { byPeriod } from '../lib/periods'
import { deriveTitle } from '../lib/title'
import { Wordmark } from './Wordmark'
import './sidebar.css'

const WIDTH_KEY = 'bergson_sidebar_width'
const MIN_WIDTH = 180
const MAX_WIDTH = 360
const DEFAULT_WIDTH = 248

function readStoredWidth(): number {
  const raw = Number(localStorage.getItem(WIDTH_KEY))
  if (Number.isFinite(raw) && raw >= MIN_WIDTH && raw <= MAX_WIDTH) return raw
  return DEFAULT_WIDTH
}

const PAGES = [
  { path: '/guide', name: 'Guide', Icon: IconBook2 },
  { path: '/guide/sources', name: 'Sources', Icon: IconBooks },
]

export function Sidebar() {
  const navigate = useNavigate()
  const location = useLocation()
  const params = useParams()
  const activeConversationId = params.conversationId ? Number(params.conversationId) : null
  const queryClient = useQueryClient()
  const [renamingId, setRenamingId] = useState<number | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [width, setWidth] = useState(readStoredWidth)
  const resizing = useRef(false)

  const { data } = useQuery({
    queryKey: ['conversations'],
    queryFn: () => api.listConversations(),
  })

  const renameMutation = useMutation({
    mutationFn: ({ id, title }: { id: number; title: string }) => api.renameConversation(id, title),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['conversations'] }),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteConversation(id),
    onSuccess: (_data, id) => {
      queryClient.invalidateQueries({ queryKey: ['conversations'] })
      if (activeConversationId === id) navigate('/new')
    },
  })

  // Resizable, bounded, persisted (localStorage — a per-browser layout
  // preference, not app state worth syncing server-side). Registered once
  // (empty deps): handleMove reads only the live pointer position, so
  // there is no stale-closure reason to re-subscribe on every width change.
  useEffect(() => {
    function handleMove(e: MouseEvent) {
      if (!resizing.current) return
      const next = Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, e.clientX))
      setWidth(next)
      localStorage.setItem(WIDTH_KEY, String(next))
    }
    function handleUp() {
      resizing.current = false
    }
    window.addEventListener('mousemove', handleMove)
    window.addEventListener('mouseup', handleUp)
    return () => {
      window.removeEventListener('mousemove', handleMove)
      window.removeEventListener('mouseup', handleUp)
    }
  }, [])

  const row = (conv: ConversationSummaryOut) => {
    const id = conv.conversation_id
    const title = conv.title ?? (conv.first_query ? deriveTitle(conv.first_query) : 'Nouvelle conversation')
    const isActive = id === activeConversationId
    return (
      <div key={id} className={`sidebar-row ${isActive ? 'is-open' : ''}`}>
        {renamingId === id ? (
          <input
            autoFocus
            aria-label="Nouveau titre"
            value={renameValue}
            onChange={(e) => setRenameValue(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && renameValue.trim()) {
                renameMutation.mutate({ id, title: renameValue.trim() })
                setRenamingId(null)
              }
              if (e.key === 'Escape') setRenamingId(null)
            }}
            onBlur={() => setRenamingId(null)}
          />
        ) : (
          <>
            <button
              type="button"
              onClick={() => navigate(`/c/${id}`)}
              aria-current={isActive ? 'page' : undefined}
              className="sidebar-title"
              title={title}
            >
              <span>{title}</span>
            </button>
            <div className="sidebar-acts">
              <button
                type="button"
                aria-label="Renommer"
                title="Renommer"
                onClick={() => {
                  setRenamingId(id)
                  setRenameValue(title)
                }}
              >
                <IconPencil size={15} />
              </button>
              <button type="button" aria-label="Supprimer" title="Supprimer" onClick={() => deleteMutation.mutate(id)}>
                <IconTrash size={15} />
              </button>
            </div>
          </>
        )}
      </div>
    )
  }

  const page = (path: string, name: string, Mark: Icon) => (
    <button
      key={path}
      type="button"
      onClick={() => navigate(path)}
      aria-current={location.pathname === path ? 'page' : undefined}
      className="sidebar-page"
    >
      <Mark size={18} aria-hidden />
      {name}
    </button>
  )

  const periods = byPeriod(data?.conversations ?? [])

  return (
    <aside className="on-water sidebar" style={{ width }}>
      <div className="sidebar-head">
        <button type="button" onClick={() => navigate('/guide')} className="sidebar-name" aria-label="Guide de Bergson-RAG">
          <Wordmark />
        </button>
        <button type="button" onClick={() => navigate('/new')} className="sidebar-new">
          <IconPlus size={18} stroke={2.6} aria-hidden />
          Nouvelle conversation
        </button>
      </div>

      <nav aria-label="Pages" className="sidebar-pages">
        {PAGES.map(({ path, name, Icon }) => page(path, name, Icon))}
      </nav>

      <nav aria-label="Conversations" className="sidebar-list">
        {periods.map(({ name, items }) => (
          <section key={name}>
            <h2>{name}</h2>
            {items.map(row)}
          </section>
        ))}
        {data && !periods.length && <p className="px-2.5 py-1.5">Aucune conversation.</p>}
      </nav>

      <div className="sidebar-foot">{page('/suivi', 'Suivi de l’utilisation', IconChartHistogram)}</div>

      <div
        onMouseDown={(e) => {
          e.preventDefault() // no text selected on the way
          resizing.current = true
        }}
        className="sidebar-handle"
        data-testid="sidebar-resize-handle"
      />
    </aside>
  )
}
