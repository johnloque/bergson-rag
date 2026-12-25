import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  IconChevronDown,
  IconChevronRight,
  IconLoader2,
  IconMessagePlus,
  IconListSearch,
  IconListTree,
  IconPencil,
  IconSettings,
  IconTrash,
} from '@tabler/icons-react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import type { ConversationSummaryOut } from '../api/types'
import { conversationPath } from '../lib/entry'
import { deriveTitle } from '../lib/title'
import { usePendingConversationsList } from '../state/pendingConversations'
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

interface SectionHeaderProps {
  icon?: ReactNode
  title: string
  open: boolean
  onToggle: () => void
}

function SectionHeader({ icon, title, open, onToggle }: SectionHeaderProps) {
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-expanded={open}
      className="flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-medium"
      style={{ color: 'var(--ink-2)' }}
    >
      {icon}
      <span className="flex-1 text-left">{title}</span>
      {open ? <IconChevronDown size={13} /> : <IconChevronRight size={13} />}
    </button>
  )
}

const PAGES = [
  { path: '/enquetes', name: 'Enquêtes', Icon: IconListTree },
  { path: '/recherche', name: 'Chercher des passages', Icon: IconListSearch },
]

function List({ rows, none }: { rows: ReactNode[]; none: string }) {
  return (
    <nav className="flex flex-col gap-0.5 pl-[19px] pr-1">
      {rows.length ? rows : (
        <p className="px-2 py-1.5 text-xs" style={{ color: 'var(--ink-2)' }}>
          {none}
        </p>
      )}
    </nav>
  )
}

export function Sidebar() {
  const navigate = useNavigate()
  const location = useLocation()
  const params = useParams()
  const activeConversationId = params.conversationId ? Number(params.conversationId) : null
  const queryClient = useQueryClient()
  const [renamingId, setRenamingId] = useState<number | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [width, setWidth] = useState(readStoredWidth)
  const [guideOpen, setGuideOpen] = useState(true)
  const [conversationsOpen, setConversationsOpen] = useState(true)
  const [searchesOpen, setSearchesOpen] = useState(true)
  const [settingsOpen, setSettingsOpen] = useState(false)
  const resizing = useRef(false)

  const { data } = useQuery({
    queryKey: ['conversations'],
    queryFn: () => api.listConversations(),
  })
  const pendingConversations = usePendingConversationsList()

  const renameMutation = useMutation({
    mutationFn: ({ id, title }: { id: number; title: string }) => api.renameConversation(id, title),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['conversations'] }),
  })

  const deleteMutation = useMutation({
    mutationFn: ({ conversation_id }: ConversationSummaryOut) => api.deleteConversation(conversation_id),
    onSuccess: (_data, { conversation_id, kind }) => {
      queryClient.invalidateQueries({ queryKey: ['conversations'] })
      if (activeConversationId === conversation_id) navigate(kind === 'chat' ? '/new' : '/recherche')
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

  const rows = (kind: ConversationSummaryOut['kind']) =>
    (data?.conversations ?? []).filter((conv) => conv.kind === kind).map((conv) => {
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
              onClick={() => navigate(conversationPath(conv))}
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
              onClick={() => deleteMutation.mutate(conv)}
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
      {/* Always goes to the Presentation screen, the app's default landing
          spot once inside (docs/legacy/frontend.md) — never back to Landing
          itself, which is only reached via the automatic per-session show
          (routes/Landing.tsx). */}
      <button
        type="button"
        onClick={() => navigate('/presentation')}
        className="w-fit rounded px-1 pt-1 text-left"
        aria-label="Présentation de Bergson-RAG"
      >
        <Wordmark size={20} />
      </button>

      <div className="flex flex-col gap-0.5">
        <SectionHeader
          title="Guide & Sources"
          open={guideOpen}
          onToggle={() => setGuideOpen((o) => !o)}
        />
        {guideOpen && (
          <div className="flex flex-col gap-0.5 pl-[19px]">
            <button
              type="button"
              onClick={() => navigate('/presentation')}
              className="rounded-md px-2 py-1.5 text-left text-xs"
              style={{ color: location.pathname === '/presentation' ? 'var(--ink)' : 'var(--ink-2)' }}
            >
              Présentation
            </button>
            <button
              type="button"
              onClick={() => navigate('/guide/utilisation')}
              className="rounded-md px-2 py-1.5 text-left text-xs"
              style={{ color: location.pathname === '/guide/utilisation' ? 'var(--ink)' : 'var(--ink-2)' }}
            >
              Guide d'utilisation
            </button>
            <button
              type="button"
              onClick={() => navigate('/guide/sources')}
              className="rounded-md px-2 py-1.5 text-left text-xs"
              style={{ color: location.pathname === '/guide/sources' ? 'var(--ink)' : 'var(--ink-2)' }}
            >
              Sources
            </button>
          </div>
        )}
      </div>

      <button
        type="button"
        onClick={() => navigate('/new')}
        className="flex w-full items-center justify-center gap-2 rounded-lg py-2 text-sm font-semibold"
        style={{ background: 'var(--corpus)', color: 'var(--on-corpus)' }}
      >
        <IconMessagePlus size={16} />
        Nouvelle conversation
      </button>

      <div className="flex flex-col gap-0.5">
        {PAGES.map(({ path, name, Icon }) => {
          const here = location.pathname.startsWith(path)
          return (
            <button
              key={path}
              type="button"
              onClick={() => navigate(path)}
              className="flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-medium"
              style={{ color: here ? 'var(--ink)' : 'var(--ink-2)', background: here ? 'var(--paper)' : 'transparent' }}
            >
              <Icon size={14} />
              {name}
            </button>
          )
        })}
      </div>

      <div className="flex flex-1 flex-col gap-0.5 overflow-y-auto">
        <SectionHeader
          title="Conversations"
          open={conversationsOpen}
          onToggle={() => setConversationsOpen((o) => !o)}
        />
        {conversationsOpen && <List rows={rows('chat')} none="Aucune conversation." />}
        <SectionHeader title="Recherches" open={searchesOpen} onToggle={() => setSearchesOpen((o) => !o)} />
        {searchesOpen && (
          <List
            rows={[
              ...pendingConversations.map((pending) => (
                <button
                  key={pending.draftId}
                  type="button"
                  onClick={() => navigate(`/recherche/nouvelle/${pending.draftId}`)}
                  className="flex w-full items-center gap-2 rounded-md px-2 py-1.5"
                  title="Création de la conversation en cours… — cliquer pour la rouvrir"
                >
                  <IconLoader2 size={13} className="shrink-0 animate-spin" style={{ color: 'var(--ink-3)' }} />
                  <span className="min-w-0 flex-1 truncate text-left text-xs" style={{ color: 'var(--ink-3)' }}>
                    {deriveTitle(pending.query)}
                  </span>
                </button>
              )),
              ...rows('search'),
            ]}
            none="Aucune recherche."
          />
        )}
      </div>

      {/* Pinned at the bottom, always visible — placeholder only, no
          controls (functional content is feat/settings-panel). */}
      <div className="border-t pt-1" style={{ borderColor: 'var(--hairline)' }}>
        <SectionHeader
          icon={<IconSettings size={14} />}
          title="Réglages"
          open={settingsOpen}
          onToggle={() => setSettingsOpen((o) => !o)}
        />
        {settingsOpen && (
          <p className="px-2 pb-1 pl-[27px] text-xs" style={{ color: 'var(--ink-3)' }}>
            Aucun réglage disponible pour le moment.
          </p>
        )}
      </div>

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
