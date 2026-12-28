import type { Analysed, Analysis, Inquiry, PassageText } from '../inquiry'
import type { Bounds, CommentState, ConversationListResponse, ConversationSummaryOut, Monitoring } from './types'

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

function within({ since, until }: Bounds): string {
  const asked = new URLSearchParams({ ...(since && { since }), ...(until && { until }) }).toString()
  return asked && `?${asked}`
}

export const api = {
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

  getMonitoring: (bounds: Bounds) => request<Monitoring>(`/monitoring${within(bounds)}`),

  /** The comment kept for the figures of this period, if any: asks nothing of Claude. */
  getComment: (bounds: Bounds) => request<CommentState>(`/monitoring/comment${within(bounds)}`),
  /** Has Claude write it, on the account of the user. */
  askComment: (bounds: Bounds) => request<CommentState>(`/monitoring/comment${within(bounds)}`, { method: 'POST' }),

  listConversations: () => request<ConversationListResponse>('/conversations'),

  renameConversation: (conversationId: number, title: string) =>
    request<ConversationSummaryOut>(`/conversations/${conversationId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    }),

  deleteConversation: (conversationId: number) =>
    request<void>(`/conversations/${conversationId}`, { method: 'DELETE' }),
}
