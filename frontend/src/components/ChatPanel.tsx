import { useEffect, useRef } from 'react'
import type { FormEvent } from 'react'
import type { Message } from '../types/chat'
import ReactMarkdown from 'react-markdown'

interface ChatPanelProps {
  characterName: string
  messages: Message[]
  input: string
  loading: boolean
  error: string
  onInputChange: (value: string) => void
  onSubmit: (event: FormEvent) => void
}

export default function ChatPanel({
  characterName,
  messages,
  input,
  loading,
  error,
  onInputChange,
  onSubmit
}: ChatPanelProps) {

  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'instant'
    })
  }, [messages, loading])

  return (
    <section className="chat-panel">

      <div className="chat">

        {messages.length === 0 && (
          <div className="welcome">
            <h2>Meet {characterName}</h2>
            <p>Start your conversation.</p>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`message ${message.role}`}
          >
            <strong>
              {message.role === 'user'
                ? 'You'
                : characterName}
            </strong>

            <div className="message-content">

              {message.content ? (

                message.role === 'assistant' ? (

                  <ReactMarkdown
                    disallowedElements={['img']}
                    unwrapDisallowed
                  >
                    {message.content}
                  </ReactMarkdown>

                ) : (

                  <p>{message.content}</p>

                )

              ) : (

                <span className="thinking">
                  Thinking...
                </span>

              )}

            </div>
          </div>
        ))}

        {error && (
          <p className="error">{error}</p>
        )}

        <div ref={bottomRef} />

      </div>

      <form className="composer" onSubmit={onSubmit}>

        <input
          value={input}
          onChange={event =>
            onInputChange(event.target.value)
          }
          placeholder={`Talk to ${characterName}...`}
          disabled={loading}
        />

        <button disabled={loading || !input.trim()}>
          Send
        </button>

      </form>

    </section>
  )
}