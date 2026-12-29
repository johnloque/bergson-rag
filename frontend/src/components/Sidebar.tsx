import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { IconMessagePlus, IconPencil, IconTrash } from '@tabler/icons-react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { deriveTitle } from '../lib/title'
import { Wordmark } from './Wordmark'

const WIDTH_KEY = 'bergson_sidebar_width'
const MIN_WIDTH = 180
const MAX_WIDTH = 360
const DEFAULT_WIDTH = 220

function readStoredWidth(): number {
  const raw = Number(localStorage.getItem(WIDTH_KEY))
  if (Number.isFinite(raw) && raw >= MIN_WIDTH && raw <= MAX_WIDTH) return raw
  return DEFAULT_WIDTH
}

const PAGES = [
  { path: '/guide', name: 'Guide' },
  { path: '/guide/sources', name: 'Sources' },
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

  const rows = (data?.conversations ?? []).map((conv) => {
      const title =
        conv.title ?? (conv.first_query ? deriveTitle(conv.first_query) : 'Nouvelle conversation')
      const isActive = conv.conversation_id === activeConversationId
      const isRenaming = renamingId === conv.conversation_id
      return (
        <div
          key={conv.conversation_id}
          className="group flex items-center gap-1 rounded-md px-2 py-1.5"
          style={{ background: isActive ? 'var(--paper)' : 'transparent' }}
        >
          {isRenaming ? (
            <input
              autoFocus
              value={renameValue}
              onChange={(e) => setRenameValue(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && renameValue.trim()) {
                  renameMutation.mutate({ id: conv.conversation_id, title: renameValue.trim() })
                  setRenamingId(null)
                }
                if (e.key === 'Escape') setRenamingId(null)
              }}
              onBlur={() => setRenamingId(null)}
              className="min-w-0 flex-1 rounded border bg-transparent px-1 text-xs"
              style={{ borderColor: 'var(--hairline)', color: 'var(--ink)' }}
            />
          ) : (
            <button
              type="button"
              onClick={() => navigate(`/c/${conv.conversation_id}`)}
              className="min-w-0 flex-1 truncate text-left text-xs"
              style={{ color: 'var(--ink)' }}
              title={title}
            >
              {title}
            </button>
          )}
          <div className="flex shrink-0 gap-0.5 opacity-0 group-focus-within:opacity-100 group-hover:opacity-100 pointer-coarse:opacity-100">
            <button
              type="button"
              aria-label="Renommer"
              onClick={() => {
                setRenamingId(conv.conversation_id)
                setRenameValue(title)
              }}
              className="rounded p-1"
              style={{ color: 'var(--ink-3)' }}
            >
              <IconPencil size={13} />
            </button>
            <button
              type="button"
              aria-label="Supprimer"
              onClick={() => deleteMutation.mutate(conv.conversation_id)}
              className="rounded p-1"
              style={{ color: 'var(--ink-3)' }}
            >
              <IconTrash size={13} />
            </button>
          </div>
        </div>
      )
    })

  return (
    <aside
      className="on-dark relative flex h-full shrink-0 flex-col gap-3 p-3"
      style={{ width, background: 'var(--paper-2)' }}
    >
      <button
        type="button"
        onClick={() => navigate('/guide')}
        className="w-fit rounded px-1 pt-1 text-left"
        aria-label="Guide de Bergson-RAG"
      >
        <Wordmark size={20} />
      </button>

      <button
        type="button"
        onClick={() => navigate('/new')}
        className="flex w-full items-center justify-center gap-2 rounded-lg py-2 text-sm font-semibold"
        style={{ background: 'var(--corpus)', color: 'var(--on-corpus)' }}
      >
        <IconMessagePlus size={16} />
        Nouvelle conversation
      </button>

      <nav aria-label="Pages" className="flex flex-col gap-0.5">
        {PAGES.map(({ path, name }) => {
          const here = location.pathname === path
          return (
            <button
              key={path}
              type="button"
              onClick={() => navigate(path)}
              aria-current={here ? 'page' : undefined}
              className="w-full rounded-md px-2 py-1.5 text-left text-[13px] font-medium"
              style={{ color: here ? 'var(--ink)' : 'var(--ink-2)', background: here ? 'var(--paper)' : 'transparent' }}
            >
              {name}
            </button>
          )
        })}
      </nav>

      <h2 id="conversations" className="px-2 text-[13px] font-medium" style={{ color: 'var(--ink-2)' }}>
        Conversations
      </h2>
      <nav aria-labelledby="conversations" className="-mt-2 flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto">
        {rows.length ? rows : (
          <p className="px-2 py-1.5 text-xs" style={{ color: 'var(--ink-2)' }}>
            Aucune conversation.
          </p>
        )}
      </nav>

      <button
        type="button"
        onClick={() => navigate('/suivi')}
        aria-current={location.pathname === '/suivi' ? 'page' : undefined}
        className="w-fit rounded-md px-2 py-1 text-left text-xs underline-offset-4 hover:underline"
        style={{ color: location.pathname === '/suivi' ? 'var(--ink)' : 'var(--ink-2)' }}
      >
        Suivi de l’utilisation
      </button>

      <div
        onMouseDown={() => {
          resizing.current = true
        }}
        className="absolute top-0 right-0 hidden h-full w-1 cursor-col-resize lg:block"
        data-testid="sidebar-resize-handle"
      />
    </aside>
  )
}
