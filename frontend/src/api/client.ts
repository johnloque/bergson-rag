import type { Analysed, Analysis, Inquiry, PassageText } from '../inquiry'
import type {
  ChunkNeighborsResponse,
  ConfidencePreviewRequest,
  ConfidencePreviewResponse,
  ConversationDetailResponse,
  ConversationListResponse,
  ConversationSummaryOut,
  RetrieveRequest,
  RetrieveResponse,
  SetChunkIdsRequest,
  SetChunkIdsResponse,
  TraceListResponse,
  TurnDetailResponse,
} from './types'

// Same origin the backend's CORS middleware allows (src/api/main.py,
// FRONTEND_DEV_ORIGIN's counterpart) — overridable for a non-default API host.
export const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = await response.json()
      detail = body.detail ? JSON.stringify(body.detail) : detail
    } catch {
      // response had no JSON body
    }
    throw new ApiError(response.status, detail)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const api = {
  retrieve: (body: RetrieveRequest) =>
    request<RetrieveResponse>('/retrieve', { method: 'POST', body: JSON.stringify(body) }),

  confidencePreview: (body: ConfidencePreviewRequest) =>
    request<ConfidencePreviewResponse>('/confidence-preview', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  getTurn: (turnId: number) => request<TurnDetailResponse>(`/turns/${turnId}`),

  // Chunk-neighbor-persistence fix (docs/legacy/ROADMAP.md): replaces the turn's
  // current included/neighbor chunk_id set wholesale, called by
  // components/ChunkRail.tsx's debounced sync effect on every
  // include/exclude change.
  setIncludedChunks: (turnId: number, body: SetChunkIdsRequest) =>
    request<SetChunkIdsResponse>(`/turns/${turnId}/included-chunks`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  setNeighborChunks: (turnId: number, body: SetChunkIdsRequest) =>
    request<SetChunkIdsResponse>(`/turns/${turnId}/neighbor-chunks`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  listTraces: () => request<TraceListResponse>('/traces'),

  getTrace: (traceId: string) => request<Inquiry>(`/traces/${encodeURIComponent(traceId)}`),

  getTracePassage: (traceId: string, passageId: string) =>
    request<PassageText>(
      `/traces/${encodeURIComponent(traceId)}/passages/${encodeURIComponent(passageId)}`,
    ),

  /** A passage cited in a thread, with what its answers quote from it. */
  getThreadPassage: (thread: string, passageId: string) =>
    request<PassageText>(`/chat/${encodeURIComponent(thread)}/passages/${encodeURIComponent(passageId)}`),

  analyseTerm: (analysis: Analysis, term: string) =>
    request<Analysed>(`/lexicon/${analysis}?term=${encodeURIComponent(term)}`),

  getChunkNeighbors: (chunkId: string) =>
    request<ChunkNeighborsResponse>(`/chunks/${chunkId}/neighbors`),

  getConversation: (conversationId: number) =>
    request<ConversationDetailResponse>(`/conversations/${conversationId}`),

  listConversations: () => request<ConversationListResponse>('/conversations'),

  renameConversation: (conversationId: number, title: string) =>
    request<ConversationSummaryOut>(`/conversations/${conversationId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    }),

  deleteConversation: (conversationId: number) =>
    request<void>(`/conversations/${conversationId}`, { method: 'DELETE' }),
}
