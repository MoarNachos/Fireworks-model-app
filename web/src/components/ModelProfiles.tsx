import { useMemo, useState } from 'react'
import type { ModelSpec } from '../types'
import { formatContextWindow } from '../lib/format'

interface Props {
  models: ModelSpec[]
  selected: string[]
  onChange: (ids: string[]) => void
  suggestedCapabilities?: string[]
  max?: number
}

/** Step 2 of the guided flow: models as rich profiles, not bare IDs. */
export default function ModelProfiles({
  models,
  selected,
  onChange,
  suggestedCapabilities = [],
  max = 4,
}: Props) {
  const [query, setQuery] = useState('')

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return models
    return models.filter((m) =>
      `${m.label} ${m.provider} ${m.family} ${m.description} ${m.capabilities.join(' ')}`
        .toLowerCase()
        .includes(q),
    )
  }, [models, query])

  const toggle = (id: string) => {
    if (selected.includes(id)) onChange(selected.filter((s) => s !== id))
    else if (selected.length < max) onChange([...selected, id])
  }

  return (
    <div>
      <div className="model-picker-bar">
        <input
          type="text"
          placeholder="Search models…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search models"
        />
        <span className="muted small">
          {selected.length}/{max} selected — pick 2 to {max} to compare
        </span>
      </div>

      <div className="model-profile-grid">
        {shown.map((m) => {
          const isSelected = selected.includes(m.id)
          const isSuggested =
            suggestedCapabilities.length > 0 &&
            m.capabilities.some((c) => suggestedCapabilities.includes(c))
          const disabled = !isSelected && selected.length >= max
          return (
            <button
              key={m.id}
              type="button"
              className={`glass-panel model-profile-card ${isSelected ? 'selected' : ''}`}
              onClick={() => toggle(m.id)}
              disabled={disabled}
              aria-pressed={isSelected}
            >
              <div className="model-card-head">
                <div>
                  <h3>{m.label}</h3>
                  <div className="muted small">
                    {[m.provider, m.family].filter(Boolean).join(' · ')}
                  </div>
                </div>
                {isSuggested && <span className="badge completed">good fit</span>}
              </div>
              {m.description && <p className="small">{m.description}</p>}
              <div className="tag-row">
                <span className="tag">{formatContextWindow(m.context_window)} ctx</span>
                {m.capabilities.map((c) => (
                  <span key={c} className="tag">{c}</span>
                ))}
              </div>
              {m.strengths.length > 0 && (
                <div className="muted small">+ {m.strengths[0]}</div>
              )}
              {m.tradeoffs.length > 0 && (
                <div className="muted small">− {m.tradeoffs[0]}</div>
              )}
            </button>
          )
        })}
      </div>
    </div>
  )
}
