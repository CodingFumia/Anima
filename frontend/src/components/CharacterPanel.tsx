import type { CharacterState } from '../types/chat'

interface CharacterPanelProps {
  name: string
  state: CharacterState
}

const STATE_LABELS: Record<CharacterState, string> = {
  idle: 'Idle',
  thinking: 'Thinking...',
  speaking: 'Responding...'
}

export default function CharacterPanel({
  name,
  state
}: CharacterPanelProps) {

  return (
    <aside className="character-panel">

      <div className={`character-stage ${state}`}>

        <div className="character-glow" />

        <img
          className="character-image"
          src="/characters/luna/idle.png"
          alt={name}
          draggable={false}
        />

      </div>

      <div className="character-info">

        <h2>{name}</h2>

        <div className={`character-status ${state}`}>

          <span className="status-dot" />

          {STATE_LABELS[state]}

        </div>

        <span className="character-model">
          Local AI Companion
        </span>

      </div>

    </aside>
  )
}