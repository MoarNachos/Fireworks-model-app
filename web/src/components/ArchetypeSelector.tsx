import type { Archetype } from '../types'

interface Props {
  archetypes: Archetype[]
  selected: string | null
  onSelect: (id: string) => void
}

/** Step 1 of the guided flow: "What are you building?" */
export default function ArchetypeSelector({ archetypes, selected, onSelect }: Props) {
  return (
    <div className="archetype-grid">
      {archetypes.map((a) => (
        <button
          key={a.id}
          type="button"
          className={`glass-panel archetype-card rise-in ${selected === a.id ? 'selected' : ''}`}
          onClick={() => onSelect(a.id)}
          aria-pressed={selected === a.id}
        >
          <div className="archetype-icon" aria-hidden="true">{a.icon}</div>
          <div className="archetype-name">{a.name}</div>
          <div className="muted small">{a.tagline}</div>
          <ul className="archetype-matters">
            {a.what_matters.slice(0, 3).map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        </button>
      ))}
    </div>
  )
}
