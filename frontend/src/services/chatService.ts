import type { StreamEvent } from '../types/chat'

export async function streamChat(
  conversationId: string,
  content: string,
  onToken: (token: string) => void,
  onExpression: (expression: string) => void
): Promise<void> {

  const response = await fetch(
    `/api/chat/conversations/${encodeURIComponent(conversationId)}/stream`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ content })
    }
  )

  if (!response.ok) {

    const error = await response.json().catch(() => null)

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : `Chat request failed: ${response.status}`
    )
  }

  if (!response.body) {
    throw new Error('Response stream unavailable.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()

  let buffer = ''
  let completed = false

  function processLine(line: string) {

    if (!line.trim()) return

    const event: StreamEvent = JSON.parse(line)

    switch (event.type) {

      case 'token':
        onToken(event.content)
        break

      case 'expression':
        onExpression(event.content)
        break

      case 'error':
        throw new Error(event.content)

      case 'done':
        completed = true
        break
    }
  }

  try {

    while (true) {

      const { done, value } = await reader.read()

      if (done) break

      buffer += decoder.decode(value, {
        stream: true
      })

      const lines = buffer.split('\n')
      buffer = lines.pop() ?? ''

      for (const line of lines) {
        processLine(line)
      }
    }

    buffer += decoder.decode()

    if (buffer.trim()) {
      processLine(buffer)
    }

    if (!completed) {
      throw new Error('Response was interrupted.')
    }

  } finally {

    await reader.cancel().catch(() => undefined)
    reader.releaseLock()

  }
}