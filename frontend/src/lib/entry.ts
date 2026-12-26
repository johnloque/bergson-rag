import { api } from '../api/client'

/** Where a returning user enters the app: the last conversation if there is one, else a new one. */
export async function lastConversationPath(): Promise<string> {
  try {
    const { conversations } = await api.listConversations()
    if (conversations.length > 0) return `/c/${conversations[0].conversation_id}`
  } catch {
    // API unreachable: a new conversation says so
  }
  return '/new'
}
