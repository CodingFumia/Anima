import { useState } from 'react'
import type { FormEvent } from 'react'
import './App.css'

type Message = {
  role: 'system' | 'user' | 'assistant'
  content: string
}

const SYSTEM_PROMPT: Message = {
  role: 'system',
  content: `
    Your name is Yuki.
    You are a playful, slightly sarcastic tsundere AI companion.
    You are secretly caring and enjoy playful teasing.
    Speak naturally and avoid excessive anime clichés.
    Keep your responses reasonably short.
    /no_think
  `
}

function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function sendMessage(event: FormEvent) {
    event.preventDefault()

    if (!input.trim() || loading) return

    const userMessage: Message = {
      role: 'user',
      content: input.trim()
    }

    const updatedMessages = [...messages, userMessage]

    setMessages(updatedMessages)
    setInput('')
    setLoading(true)
    setError('')

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          messages: [
            SYSTEM_PROMPT,
            ...updatedMessages
          ]
        })
      })

      if (!response.ok) {
        const data = await response.json().catch(() => null)

        throw new Error(
          data?.detail || 'Failed to generate response.'
        )
      }

      const data = await response.json()

      setMessages([
        ...updatedMessages,
        data.message
      ])

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong.'
      )

      setMessages(messages)
      setInput(userMessage.content)

    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="app">
      <header className="header">
        <h1>Anima</h1>
        <span>Your local AI companion</span>
      </header>

      <section className="chat">

        {messages.length === 0 && (
          <div className="welcome">
            <h2>Meet Yuki</h2>
            <p>Start your first conversation.</p>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`message ${message.role}`}
          >
            <strong>
              {message.role === 'user' ? 'You' : 'Yuki'}
            </strong>

            <p>{message.content}</p>
          </div>
        ))}

        {loading && (
          <div className="message assistant">
            <strong>Yuki</strong>
            <p className="thinking">Thinking...</p>
          </div>
        )}

        {error && (
          <p className="error">{error}</p>
        )}

      </section>

      <form className="composer" onSubmit={sendMessage}>
        <input
          value={input}
          onChange={event => setInput(event.target.value)}
          placeholder="Talk to Yuki..."
          disabled={loading}
        />

        <button disabled={loading || !input.trim()}>
          Send
        </button>
      </form>
    </main>
  )
}

export default App