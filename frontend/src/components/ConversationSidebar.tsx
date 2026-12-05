import { useState } from 'react'

import type { FormEvent } from 'react'
import type { Conversation } from '../types/conversation'

interface ConversationSidebarProps {

  conversations: Conversation[]
  activeId: string | null
  disabled: boolean

  onNew: () => void

  onSelect: (
    conversationId: string
  ) => void

  onRename: (
    conversationId: string,
    title: string
  ) => Promise<void>

  onDelete: (
    conversationId: string
  ) => void

}


function formatDate(value: string) {

  // Our current backend stores naive UTC timestamps.
  const utc = /Z$|[+-]\d{2}:\d{2}$/.test(value)
    ? value
    : `${value}Z`

  const date = new Date(utc)

  if (Number.isNaN(date.getTime())) {
    return ''
  }

  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  })
}


export default function ConversationSidebar({

  conversations,
  activeId,
  disabled,

  onNew,
  onSelect,
  onRename,
  onDelete

}: ConversationSidebarProps) {

  const [editingId, setEditingId] =
    useState<string | null>(null)

  const [title, setTitle] = useState('')


  function startEditing(conversation: Conversation) {

    setEditingId(conversation.id)
    setTitle(conversation.title)

  }


  async function finishEditing(event: FormEvent) {

    event.preventDefault()

    if (!editingId || !title.trim()) return

    await onRename(editingId, title.trim())

    setEditingId(null)

  }


  function confirmDelete(conversation: Conversation) {

    const confirmed = window.confirm(
      `Delete "${conversation.title}" permanently?`
    )

    if (confirmed) {
      onDelete(conversation.id)
    }

  }


  return (

    <aside className="conversation-sidebar">

      <div className="sidebar-header">

        <h2>Conversations</h2>

        <button
          className="icon-button"
          title="New conversation"
          aria-label="New conversation"
          disabled={disabled}
          onClick={onNew}
        >
          +
        </button>

      </div>


      <button
        className="new-conversation-button"
        disabled={disabled}
        onClick={onNew}
      >
        + New conversation
      </button>


      <div className="conversation-list">

        {conversations.length === 0 && (

          <p className="sidebar-empty">
            No conversations yet.
          </p>

        )}


        {conversations.map(conversation => (

          <div
            key={conversation.id}
            className={`conversation-item ${
              activeId === conversation.id
                ? 'active'
                : ''
            }`}
          >

            {editingId === conversation.id ? (

              <form
                className="rename-form"
                onSubmit={finishEditing}
              >

                <input
                  autoFocus
                  maxLength={255}
                  value={title}
                  disabled={disabled}
                  onChange={event =>
                    setTitle(event.target.value)
                  }
                  onKeyDown={event => {

                    if (event.key === 'Escape') {
                      setEditingId(null)
                    }

                  }}
                />

                <button
                  type="submit"
                  disabled={disabled || !title.trim()}
                >
                  Save
                </button>

              </form>

            ) : (

              <>

                <button
                  className="conversation-select"
                  disabled={disabled}
                  onClick={() =>
                    onSelect(conversation.id)
                  }
                >

                  <span className="conversation-title">
                    {conversation.title}
                  </span>

                  <span className="conversation-date">
                    {formatDate(conversation.updated_at)}
                  </span>

                </button>


                <div className="conversation-actions">

                  <button
                    className="icon-button"
                    title="Rename conversation"
                    aria-label="Rename conversation"
                    disabled={disabled}
                    onClick={() =>
                      startEditing(conversation)
                    }
                  >
                    ✎
                  </button>

                  <button
                    className="icon-button delete-button"
                    title="Delete conversation"
                    aria-label="Delete conversation"
                    disabled={disabled}
                    onClick={() =>
                      confirmDelete(conversation)
                    }
                  >
                    ×
                  </button>

                </div>

              </>

            )}

          </div>

        ))}

      </div>


      <div className="sidebar-footer">
        Conversations stored locally
      </div>

    </aside>

  )
}