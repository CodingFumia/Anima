import type { CharacterState } from '../types/chat'
import type { Character } from '../types/character'

interface CharacterPanelProps {
  character: Character
  state: CharacterState
  expression: string
}

const STATE_LABELS: Record<CharacterState, string> = {
  idle: 'Idle',
  thinking: 'Thinking...',
  speaking: 'Responding...'
}

export default function CharacterPanel({
  character,
  state,
  expression
}: CharacterPanelProps) {

  const activeExpression =
    character.expressions[expression]
    ?? character.expressions[character.default_expression]

  return (
    <aside className="character-panel">

      <div className={`character-stage ${state}`}>

        <div className="character-glow" />

        {Object.entries(character.expressions).map(
          ([name, config]) => (

            <img
              key={name}
              className={
                `character-image ${
                  config === activeExpression ? 'active' : ''
                }`
              }
              src={config.image}
              alt={`${character.name} — ${name}`}
              draggable={false}
              aria-hidden={config !== activeExpression}
            />

          )
        )}

      </div>

      <div className="character-info">

        <h2>{character.name}</h2>

        <div className={`character-status ${state}`}>

          <span className="status-dot" />

          {STATE_LABELS[state]}

        </div>

        <span className="character-expression">
          {expression}
        </span>

        <span className="character-model">
          Local AI Companion
        </span>

      </div>

    </aside>
  )
}