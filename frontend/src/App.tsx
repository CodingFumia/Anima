import { useEffect, useState } from 'react'

import CharacterPanel from './components/CharacterPanel'
import ChatPanel from './components/ChatPanel'
import ConversationSidebar from './components/ConversationSidebar'
import ProfileSettings from './components/ProfileSettings'

import { getCharacter } from './services/characterService'
import { useConversation } from './hooks/useConversation'

import type { Character } from './types/character'

import './App.css'


const CHARACTER_ID = 'luna'


interface WorkspaceProps {
  character: Character
}


function Workspace({ character }: WorkspaceProps) {

  const conversation = useConversation(character)

  const [sidebarOpen, setSidebarOpen] =
    useState(true)
  const [profileOpen, setProfileOpen] = useState(false)

  const disabled =
    conversation.busy ||
    conversation.initializing

  const activeConversation =
    conversation.conversations.find(
      item => item.id === conversation.activeId
    )

  return (

    <main className="app">

      <header className="header">

        <div className="header-left">

          <button
            className="sidebar-toggle"
            title="Toggle conversations"
            aria-label="Toggle conversations"
            aria-expanded={sidebarOpen}
            onClick={() =>
              setSidebarOpen(previous => !previous)
            }
          >
            ☰
          </button>

          <div>

            <h1>Anima</h1>

            <span>Your local AI companion</span>

          </div>

        </div>


        <div className="header-right">

          {!sidebarOpen && (

            <button
              className="sidebar-toggle"
              disabled={disabled}
              title="New conversation"
              aria-label="New conversation"
              onClick={conversation.newConversation}
            >
              +
            </button>

          )}

          <div className="local-label">
            Local inference
          </div>

          <button
            type="button"
            className="sidebar-toggle"
            aria-label="Profile settings"
            title="Profile settings"
            aria-haspopup="dialog"
            onClick={() => setProfileOpen(true)}
          >
            ⚙
          </button>

        </div>

      </header>


      <div
        className={`workspace ${
          sidebarOpen ? 'with-sidebar' : ''
        }`}
      >

        {sidebarOpen && (

          <ConversationSidebar

            conversations={
              conversation.conversations
            }

            activeId={conversation.activeId}
            disabled={disabled}

            onNew={conversation.newConversation}

            onSelect={
              conversation.selectConversation
            }

            onRename={conversation.rename}
            onDelete={conversation.remove}

          />

        )}


        <CharacterPanel

          character={character}

          state={conversation.characterState}

          expression={conversation.expression}

        />


        <div className="conversation-content">

          {activeConversation && (

            <div className="conversation-heading">

              {activeConversation.title}

            </div>

          )}


          {conversation.initializing ? (

            <div className="empty-conversation">

              <p>Loading conversations...</p>

            </div>

          ) : !conversation.activeId ? (

            <div className="empty-conversation">

              <h2>Start a conversation</h2>

              <p>
                {character.name} is ready to talk.
              </p>

              <button
                disabled={disabled}
                onClick={conversation.newConversation}
              >
                New conversation
              </button>

              {conversation.error && (

                <p className="error">
                  {conversation.error}
                </p>

              )}

            </div>

          ) : (

            <ChatPanel

              characterName={character.name}

              messages={conversation.messages}

              input={conversation.input}

              loading={disabled}

              error={conversation.error}

              onInputChange={conversation.setInput}

              onSubmit={event => {

                event.preventDefault()

                void conversation.sendMessage()

              }}

            />

          )}

        </div>

      </div>

      {profileOpen && <ProfileSettings onDismiss={() => setProfileOpen(false)} />}

    </main>
  )
}


function App() {

  const [character, setCharacter] =
    useState<Character | null>(null)

  const [error, setError] = useState('')


  useEffect(() => {

    let cancelled = false

    getCharacter(CHARACTER_ID)

      .then(data => {

        if (!cancelled) {
          setCharacter(data)
        }

      })

      .catch(err => {

        if (!cancelled) {

          setError(
            err instanceof Error
              ? err.message
              : 'Failed to load character.'
          )

        }

      })

    return () => {
      cancelled = true
    }

  }, [])


  if (error) {

    return (

      <main className="app startup-screen">

        <h1>Anima</h1>

        <p className="error">{error}</p>

        <button
          onClick={() => window.location.reload()}
        >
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

    <Workspace
      key={character.id}
      character={character}
    />

  )
}

export default App
