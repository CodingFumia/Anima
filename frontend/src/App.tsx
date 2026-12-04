import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import CharacterPanel from './components/CharacterPanel'
import ChatPanel from './components/ChatPanel'

import { getCharacter } from './services/characterService'
import { streamChat } from './services/chatService'

import type { Character } from './types/character'

import type {
  Message,
  CharacterState
} from './types/chat'

import './App.css'

const CHARACTER_ID = 'luna'

function App() {

  const [character, setCharacter] =
    useState<Character | null>(null)

  const [characterError, setCharacterError] =
    useState('')

  const [messages, setMessages] =
    useState<Message[]>([])

  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [characterState, setCharacterState] =
    useState<CharacterState>('idle')

  const [expression, setExpression] =
    useState('idle')

  useEffect(() => {

    let cancelled = false

    getCharacter(CHARACTER_ID)
      .then(data => {

        if (cancelled) return

        setCharacter(data)
        setExpression(data.default_expression)

      })
      .catch(err => {

        if (cancelled) return

        setCharacterError(
          err instanceof Error
            ? err.message
            : 'Could not load character.'
        )

      })

    return () => {
      cancelled = true
    }

  }, [])

  async function sendMessage(event: FormEvent) {

    event.preventDefault()

    if (!input.trim() || loading || !character) {
      return
    }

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
    setExpression(character.default_expression)

    let assistantContent = ''

    try {

      await streamChat(

        character.id,
        history,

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

        },

        newExpression => {

          if (character.expressions[newExpression]) {
            setExpression(newExpression)
          }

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
      setExpression(character.default_expression)

    } finally {

      setLoading(false)
      setCharacterState('idle')

    }
  }

  if (characterError) {
    return (
      <main className="app startup-screen">
        <h1>Anima</h1>
        <p className="error">{characterError}</p>
        <button onClick={() => window.location.reload()}>
          Retry
        </button>
      </main>
    )
  }

  if (!character) {
    return (
      <main className="app startup-screen">
        <h1>Anima</h1>
        <p className="thinking">
          Loading companion...
        </p>
      </main>
    )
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
          character={character}
          state={characterState}
          expression={expression}
        />

        <ChatPanel
          characterName={character.name}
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