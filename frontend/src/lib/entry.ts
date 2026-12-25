import { api } from '../api/client'
import type { ConversationSummaryOut } from '../api/types'

export const conversationPath = ({ kind, conversation_id }: Pick<ConversationSummaryOut, 'kind' | 'conversation_id'>) =>
  `/${kind === 'chat' ? 'c' : 'recherche'}/${conversation_id}`

// Used by Landing.tsx's returning-session skip to enter the app directly
// (Sprint 8's returning-user rule: last conversation if one exists, else a
// fresh one).
export async function lastConversationPath(): Promise<string> {
  try {
    const { conversations } = await api.listConversations()
    if (conversations.length > 0) return conversationPath(conversations[0])
  } catch {
    // API unreachable — fall through to a fresh conversation.
  }
  return '/new'
}
