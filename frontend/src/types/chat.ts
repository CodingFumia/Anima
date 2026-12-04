export type MessageRole =
  | 'system'
  | 'user'
  | 'assistant'

export interface Message {
  role: MessageRole
  content: string
}

export type CharacterState =
  | 'idle'
  | 'thinking'
  | 'speaking'

export type StreamEvent =
  | { type: 'token'; content: string }
  | { type: 'expression'; content: string }
  | { type: 'error'; content: string }
  | { type: 'done' }