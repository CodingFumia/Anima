import type {
  Conversation,
  ConversationDetail
} from '../types/conversation'

const BASE_URL = '/api/conversations'

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {

  const response = await fetch(path, options)

  if (!response.ok) {

    const error = await response.json().catch(() => null)

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : `Request failed: ${response.status}`
    )
  }

  if (response.status === 204) {
    return undefined as T
  }

  return response.json()
}

export function listConversations(
  characterId: string
): Promise<Conversation[]> {

  return request(
    `${BASE_URL}?character_id=${encodeURIComponent(characterId)}`
  )
}

export function getConversation(
  conversationId: string
): Promise<ConversationDetail> {

  return request(
    `${BASE_URL}/${encodeURIComponent(conversationId)}`
  )
}

export function createConversation(
  characterId: string
): Promise<Conversation> {

  return request(BASE_URL, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      character_id: characterId,
      title: 'New conversation'
    })
  })
}

export function renameConversation(
  conversationId: string,
  title: string
): Promise<Conversation> {

  return request(
    `${BASE_URL}/${encodeURIComponent(conversationId)}`,
    {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ title })
    }
  )
}

export function deleteConversation(
  conversationId: string
): Promise<void> {

  return request(
    `${BASE_URL}/${encodeURIComponent(conversationId)}`,
    {
      method: 'DELETE'
    }
  )
}