import { useState } from 'react'
import type { FormEvent } from 'react'

import CharacterPanel from './components/CharacterPanel'
import ChatPanel from './components/ChatPanel'

import { streamChat } from './services/chatService'

import type {
  Message,
  CharacterState
} from './types/chat'

import './App.css'

const CHARACTER_NAME = 'Luna'

const SYSTEM_PROMPT: Message = {
  role: 'system',
  content: `
    Your name is Luna.

    You are a playful, slightly sarcastic
    tsundere AI companion.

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

  const [characterState, setCharacterState] =
    useState<CharacterState>('idle')

  async function sendMessage(event: FormEvent) {

    event.preventDefault()

    if (!input.trim() || loading) return

    const userMessage: Message = {
      role: 'user',
      content: input.trim()
    }

    const assistantMessage: Message = {
      role: 'assistant',
      content: ''
    }

    const history = [...messages, userMessage]

    setMessages([...history, assistantMessage])
    setInput('')
    setLoading(true)
    setError('')
    setCharacterState('thinking')

    let assistantContent = ''

    try {

      await streamChat(
        [SYSTEM_PROMPT, ...history],

        token => {

          assistantContent += token

          setCharacterState('speaking')

          setMessages([
            ...history,
            {
              role: 'assistant',
              content: assistantContent
            }
          ])
        }
      )

      if (!assistantContent.trim()) {
        throw new Error(
          'The model returned no final response.'
        )
      }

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
      setCharacterState('idle')

    }
  }

  return (
    <main className="app">

      <header className="header">

        <div>
          <h1>Anima</h1>
          <span>Your local AI companion</span>
        </div>

        <div className="local-label">
          Local inference
        </div>

      </header>

      <div className="workspace">

        <CharacterPanel
          name={CHARACTER_NAME}
          state={characterState}
        />

        <ChatPanel
          characterName={CHARACTER_NAME}
          messages={messages}
          input={input}
          loading={loading}
          error={error}
          onInputChange={setInput}
          onSubmit={sendMessage}
        />

      </div>

    </main>
  )
}

export default App