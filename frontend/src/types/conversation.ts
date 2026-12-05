export interface Conversation {
  id: string
  character_id: string
  title: string
  created_at: string
  updated_at: string
}

export interface StoredMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  expression: string | null
  created_at: string
}

export interface ConversationDetail extends Conversation {
  messages: StoredMessage[]
}