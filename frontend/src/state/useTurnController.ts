import { useCallback, useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { api } from '../api/client'
import type { ChunkResult } from '../api/types'
import { CHUNK_RAIL_TOP_K } from '../lib/retrievalConfig'
import { cacheChunks, getCachedChunk } from './chunkCache'
import { getPendingConversation, startOrAttachPendingConversation } from './pendingConversations'
import type { RetrieveFilterParams } from './retrievalFilter'
import { useTurnUi } from './turnUi'

export type StepState = 'pending' | 'active' | 'done'

// How long the hydrate effect below will keep polling GET /turns/{id} for a
// turn whose retrieved_chunks come back empty before giving up and showing
// it anyway (see the hydrate effect's own comment for why empty means "not
// finished", not "nothing found"). 30 * 2s = 60s, comfortably above this
// deployment's observed worst-case /retrieve latency.
const HYDRATE_MAX_RETRIES = 30
const HYDRATE_RETRY_DELAY_MS = 2000

export interface TurnControllerOptions {
  /** Set for a turn already persisted — hydrates from GET /turns/{id}. */
  turnId?: number
  /** Set only for a brand-new turn about to be created. */
  pendingQuery?: string
  /** Conversation this new turn belongs to; undefined starts a new conversation. */
  conversationId?: number
  /** Set only for a brand-new conversation's first turn — the id in the
   * `/recherche/nouvelle/:draftId` URL. Routes the initial /retrieve call through
   * state/pendingConversations.ts instead of calling it directly, so
   * revisiting the same `/recherche/nouvelle/:draftId` (sidebar click, browser back)
   * reattaches to it instead of firing a second one. */
  draftId?: string
  /** work_ids/date_range for this turn's /retrieve call, snapshotted from
   * the filter control at submit time (routes/Conversation.tsx) — omitted
   * fields mean "no filter", per /retrieve's documented default behavior.
   * Not read on the draftId path: that /retrieve call already ran (or is
   * running) via state/pendingConversations.ts by the time this mounts, so
   * whatever filterParams it started with there is what's used. */
  filterParams?: RetrieveFilterParams
  onCreated?: (turnId: number, conversationId: number) => void
  /** Called when `draftId` doesn't resolve to anything startable — no
   * pending/errored entry for it and no query to start fresh with either
   * (e.g. a stale /recherche/nouvelle/:draftId visit after that submission already
   * resolved and was dropped from the pending list). */
  onUnknownDraft?: () => void
}

export function useTurnController(options: TurnControllerOptions) {
  const turnUi = useTurnUi()
  const queryClient = useQueryClient()
  const [turnId, setTurnId] = useState<number | null>(options.turnId ?? null)
  const [conversationId, setConversationId] = useState<number | null>(
    options.conversationId ?? null,
  )
  const [query, setQuery] = useState(options.pendingQuery ?? '')
  const [chunks, setChunks] = useState<ChunkResult[]>([])
  const [retrieveState, setRetrieveState] = useState<StepState>('pending')
  const [error, setError] = useState<string | null>(null)
  // Undefined stays undefined for a hydrated turn (options.turnId only,
  // see the hydrate effect below) — this branch doesn't persist a turn's
  // applied filter server-side, so "unknown" must stay distinguishable
  // from "no filter was applied" (lib/retrievalScope.ts).
  const [filterParams, setFilterParams] = useState<RetrieveFilterParams | undefined>(
    options.filterParams,
  )
  const hasStarted = useRef(false)

  // /retrieve: submitting a query creates its turn — and persists the
  // retrieved chunk set against it — immediately. turn_id/conversation_id
  // are known as soon as this resolves, so `onCreated` (the /recherche -> /recherche/{id}
  // redirect) fires here too. This path is for a
  // follow-up turn in an already-existing conversation only — a brand-new
  // conversation's first turn always goes through `runDraftTurn` below.
  const runNewTurn = useCallback(
    async (submittedQuery: string) => {
      setQuery(submittedQuery)
      setError(null)
      setRetrieveState('active')
      try {
        const response = await api.retrieve({
          query: submittedQuery,
          top_k: CHUNK_RAIL_TOP_K,
          conversation_id: options.conversationId,
          ...options.filterParams,
        })
        cacheChunks(response.chunks)
        setChunks(response.chunks)
        setRetrieveState('done')
        setTurnId(response.turn_id)
        setConversationId(response.conversation_id)
        turnUi.initTurn(
          response.turn_id,
          response.chunks.map((c) => c.chunk_id),
        )
        void queryClient.invalidateQueries({ queryKey: ['conversation', response.conversation_id] })
        options.onCreated?.(response.turn_id, response.conversation_id)
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e))
        setRetrieveState('pending')
      }
    },
    [options, queryClient, turnUi],
  )

  // A brand-new conversation's first turn: the /retrieve call itself is
  // owned by state/pendingConversations.ts, keyed by `draftId` (the
  // `/recherche/nouvelle/:draftId` URL), not by this component — see that module's
  // docstring for why. This function just attaches to it and mirrors the
  // result into local state exactly like `runNewTurn` above.
  const runDraftTurn = useCallback(
    async (draftId: string, submittedQuery: string) => {
      setQuery(submittedQuery)
      setError(null)
      setRetrieveState('active')
      try {
        const result = await startOrAttachPendingConversation(queryClient, draftId, submittedQuery)
        cacheChunks(result.chunks)
        setChunks(result.chunks)
        setRetrieveState('done')
        setTurnId(result.turnId)
        setConversationId(result.conversationId)
        turnUi.initTurn(
          result.turnId,
          result.chunks.map((c) => c.chunk_id),
        )
        void queryClient.invalidateQueries({ queryKey: ['conversation', result.conversationId] })
        options.onCreated?.(result.turnId, result.conversationId)
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e))
        setRetrieveState('pending')
      }
    },
    [options, queryClient, turnUi],
  )

  // Auto-start a brand-new turn exactly once — via the draft-attaching path
  // when `draftId` is set, directly otherwise (an existing conversation's
  // follow-up turn, which needs no cross-navigation resumability since its
  // conversation already has a stable, always-reachable sidebar entry).
  useEffect(() => {
    if (hasStarted.current) return
    if (options.draftId) {
      hasStarted.current = true
      const draftId = options.draftId
      const existing = getPendingConversation(draftId)
      const initialQuery = existing?.query ?? options.pendingQuery
      if (!initialQuery) {
        options.onUnknownDraft?.()
        return
      }
      // The draftId path's /retrieve call is owned by
      // state/pendingConversations.ts, started from routes/Conversation.tsx
      // before this ever mounts — filterParams was captured there, not
      // passed as a prop to this instance, so it has to be read back off
      // the pending entry rather than off `options`.
      setFilterParams(existing?.filterParams)
      void runDraftTurn(draftId, initialQuery)
    } else if (options.pendingQuery) {
      hasStarted.current = true
      void runNewTurn(options.pendingQuery)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [options.pendingQuery, options.draftId])

  // Hydrate a persisted turn.
  useEffect(() => {
    if (!options.turnId || options.pendingQuery) return
    let cancelled = false
    const id = options.turnId
    async function hydrate(attempt = 0) {
      try {
        const detail = await api.getTurn(id)
        if (cancelled) return

        // Persisted at turn creation (src/api/persistence.py's create_turn),
        // before /retrieve's own filtered_hybrid_search + rerank ever run —
        // so it's already known and set here even while the poll below is
        // still waiting on retrieved_chunks, letting the "sources
        // considered" detail (lib/retrievalScope.ts) show up as soon as the
        // request was actually sent, not just once retrieval completes.
        setFilterParams({
          work_ids: detail.work_ids ?? undefined,
          date_range: detail.date_range ?? undefined,
        })

        // persistence.create_turn (src/api/persistence.py) commits the turn
        // well before /retrieve finishes hybrid search + reranking and
        // saves its retrieved_chunks (src/api/main.py) — so a turn hydrated
        // right in that window (this page reached before the client that
        // started it ever saw /retrieve resolve: a hard refresh, or the
        // sidebar's real row appearing early via React Query's default
        // refetch-on-window-focus while the conversation's first retrieve
        // is still running) can legitimately come back with none yet.
        // Reporting that as "done" was the actual bug here: it showed a
        // checkmark plus an empty chunk rail as if
        // retrieval had genuinely found nothing, when it just hadn't
        // finished. Poll briefly instead — hybrid search over a real corpus
        // always returns top_k candidates once it runs, so an empty result
        // means "not finished", never "nothing found".
        if (detail.retrieved_chunks.length === 0 && attempt < HYDRATE_MAX_RETRIES) {
          setRetrieveState('active')
          await new Promise((resolve) => setTimeout(resolve, HYDRATE_RETRY_DELAY_MS))
          if (!cancelled) await hydrate(attempt + 1)
          return
        }

        setConversationId(detail.conversation_id)
        setQuery(detail.query)
        // GET /turns/{id} now re-fetches chunk content live from Qdrant
        // (src/api/main.py:get_turn), so it's as authoritative as the
        // in-session cache — prefer it, falling back to the cache only for
        // a chunk Qdrant no longer has (reindex since this turn was
        // recorded, src/api/models.py's accepted limitation).
        const hydratedChunks = detail.retrieved_chunks.map((rc) =>
          rc.text ? rc : (getCachedChunk(rc.chunk_id) ?? rc),
        )
        cacheChunks(hydratedChunks)
        setChunks(hydratedChunks)
        setRetrieveState('done')
        turnUi.initTurn(
          id,
          detail.retrieved_chunks.map((rc) => rc.chunk_id),
          detail.included_chunk_ids,
          detail.neighbor_chunks,
        )
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e))
      }
    }
    void hydrate()
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [options.turnId])

  return {
    turnId,
    conversationId,
    query,
    chunks,
    filterParams,
    retrieveState,
    error,
  }
}
