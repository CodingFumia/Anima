import { useEffect, useRef, useState } from 'react'

import type { Character } from '../types/character'

import type {
  Message,
  CharacterState
} from '../types/chat'

import type {
  Conversation,
  ConversationDetail
} from '../types/conversation'

import {
  listConversations,
  getConversation,
  createConversation,
  renameConversation,
  deleteConversation
} from '../services/conversationService'

import { streamChat } from '../services/chatService'


export function useConversation(
  character: Character
) {

  const [conversations, setConversations] =
    useState<Conversation[]>([])

  const [activeId, setActiveId] =
    useState<string | null>(null)

  const [messages, setMessages] =
    useState<Message[]>([])

  const [input, setInput] = useState('')
  const [error, setError] = useState('')

  const [initializing, setInitializing] =
    useState(true)

  const [busy, setBusy] = useState(false)
  const [generating, setGenerating] = useState(false)

  const [characterState, setCharacterState] =
    useState<CharacterState>('idle')

  const [expression, setExpression] =
    useState(character.default_expression)

  const operationLock = useRef(false)


  function getErrorMessage(err: unknown): string {

    return err instanceof Error
      ? err.message
      : 'Something went wrong.'
  }


  function restoreConversation(
    conversation: ConversationDetail
  ) {

    setActiveId(conversation.id)

    setMessages(
      conversation.messages.map(message => ({
        role: message.role,
        content: message.content
      }))
    )

    const lastAssistantMessage =
      [...conversation.messages]
        .reverse()
        .find(message => message.role === 'assistant')

    const savedExpression =
      lastAssistantMessage?.expression

    setExpression(
      savedExpression &&
      Object.hasOwn(character.expressions, savedExpression)
        ? savedExpression
        : character.default_expression
    )

    setCharacterState('idle')
    setInput('')
  }


  function clearConversation() {

    setActiveId(null)
    setMessages([])
    setInput('')
    setExpression(character.default_expression)
    setCharacterState('idle')
  }


  async function refreshConversations() {

    const result = await listConversations(character.id)

    setConversations(result)

    return result
  }


  async function runOperation(
    operation: () => Promise<void>
  ) {

    if (operationLock.current || initializing) {
      return
    }

    operationLock.current = true

    setBusy(true)
    setError('')

    try {

      await operation()

    } catch (err) {

      setError(getErrorMessage(err))

    } finally {

      operationLock.current = false
      setBusy(false)

    }
  }


  // Initialize conversation history.

  useEffect(() => {

    let cancelled = false

    async function initialize() {

      setInitializing(true)
      setError('')

      try {

        const result = await listConversations(
          character.id
        )

        if (cancelled) return

        setConversations(result)

        if (result.length > 0) {

          const latest = await getConversation(
            result[0].id
          )

          if (cancelled) return

          restoreConversation(latest)

        } else {

          clearConversation()

        }

      } catch (err) {

        if (!cancelled) {
          setError(getErrorMessage(err))
        }

      } finally {

        if (!cancelled) {
          setInitializing(false)
        }

      }
    }

    void initialize()

    return () => {
      cancelled = true
    }

  }, [character.id])


  // Create a new conversation.

  async function newConversation() {

    await runOperation(async () => {

      const conversation = await createConversation(
        character.id
      )

      restoreConversation({
        ...conversation,
        messages: []
      })

      await refreshConversations()

    })
  }


  // Load an existing conversation.

  async function selectConversation(
    conversationId: string
  ) {

    if (conversationId === activeId) return

    await runOperation(async () => {

      const conversation = await getConversation(
        conversationId
      )

      restoreConversation(conversation)

    })
  }


  // Rename an existing conversation.

  async function rename(
    conversationId: string,
    title: string
  ) {

    const normalizedTitle = title.trim()

    if (!normalizedTitle) return

    await runOperation(async () => {

      await renameConversation(
        conversationId,
        normalizedTitle
      )

      await refreshConversations()

    })
  }


  // Delete an existing conversation.

  async function remove(
    conversationId: string
  ) {

    await runOperation(async () => {

      await deleteConversation(conversationId)

      if (activeId === conversationId) {
        clearConversation()
      }

      const remaining =
        await refreshConversations()

      if (
        activeId === conversationId &&
        remaining.length > 0
      ) {

        const next = await getConversation(
          remaining[0].id
        )

        restoreConversation(next)

      }
    })
  }


  // Send a message and stream the assistant response.

  async function sendMessage() {

    const content = input.trim()

    if (
      !content ||
      !activeId ||
      operationLock.current ||
      initializing
    ) {
      return
    }

    const conversationId = activeId
    const previousMessages = messages
    const previousExpression = expression

    const history: Message[] = [
      ...messages,
      {
        role: 'user',
        content
      }
    ]

    await runOperation(async () => {

      setGenerating(true)
      setInput('')

      setCharacterState('thinking')
      setExpression(character.default_expression)

      setMessages([
        ...history,
        {
          role: 'assistant',
          content: ''
        }
      ])

      let assistantContent = ''

      let activeExpression =
        character.default_expression

      let generationCompleted = false

      try {

        await streamChat(

          conversationId,
          content,

          token => {

            assistantContent += token

            if (assistantContent.trim()) {
              setCharacterState('speaking')
            }

            setMessages([
              ...history,
              {
                role: 'assistant',
                content: assistantContent
              }
            ])

          },

          newExpression => {

            if (
              Object.hasOwn(
                character.expressions,
                newExpression
              )
            ) {
              activeExpression = newExpression
              setExpression(newExpression)
            }
          }
        )

        generationCompleted = true

        // Reload authoritative database state.

        const saved = await getConversation(
          conversationId
        )

        restoreConversation(saved)

        await refreshConversations()

      } catch (err) {

        // If a connection fails after the database commit,
        // reconcile with the backend before retrying.

        try {

          const saved = await getConversation(
            conversationId
          )

          restoreConversation(saved)

          const newMessages = saved.messages.slice(
            previousMessages.length
          )

          const exchangeSaved =
            newMessages.length >= 2 &&
            newMessages[0].role === 'user' &&
            newMessages[0].content === content &&
            newMessages[1].role === 'assistant'

          if (!exchangeSaved) {
            setInput(content)
          }

        } catch {

          if (!generationCompleted) {

            setMessages(previousMessages)
            setExpression(previousExpression)
            setInput(content)

          } else {

            setExpression(activeExpression)

          }

        }

        throw err

      } finally {

        setGenerating(false)
        setCharacterState('idle')

      }
    })
  }


  return {

    conversations,
    activeId,
    messages,

    input,
    setInput,

    error,
    busy,
    generating,
    initializing,

    characterState,
    expression,

    newConversation,
    selectConversation,
    rename,
    remove,
    sendMessage

  }
}