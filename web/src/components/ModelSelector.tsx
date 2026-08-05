import type { ModelSpec } from '../types'

interface Props {
  models: ModelSpec[]
  selected: string[]
  onChange: (ids: string[]) => void
  max?: number
}

export default function ModelSelector({ models, selected, onChange, max = 4 }: Props) {
  const toggle = (id: string) => {
    if (selected.includes(id)) {
      onChange(selected.filter((s) => s !== id))
    } else if (selected.length < max) {
      onChange([...selected, id])
    }
  }
  return (
    <div>
      {models.map((m) => (
        <label
          key={m.id}
          className={`model-check${selected.includes(m.id) ? ' selected' : ''}`}
        >
          <input
            type="checkbox"
            checked={selected.includes(m.id)}
            onChange={() => toggle(m.id)}
          />
          <span>
            {m.label}
            <span className="muted small"> — {m.id.split('/').pop()}</span>
          </span>
        </label>
      ))}
      <div className="muted small">
        {selected.length}/{max} selected
      </div>
    </div>
  )
}
