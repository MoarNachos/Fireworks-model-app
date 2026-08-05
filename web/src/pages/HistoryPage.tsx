import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import type { Archetype, ModelSpec, RunStatus } from '../types'
import HistoryCard from '../components/HistoryCard'

/** "What We're Learning" — a visual history of experiments, not a table. */
export default function HistoryPage() {
  const [runs, setRuns] = useState<RunStatus[] | null>(null)
  const [models, setModels] = useState<ModelSpec[]>([])
  const [archetypes, setArchetypes] = useState<Archetype[]>([])
  const [query, setQuery] = useState('')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.listRuns(100).then(setRuns).catch((e) => setError(String(e)))
    api.models().then(setModels).catch(() => {})
    api.archetypes().then(setArchetypes).catch(() => {})
  }, [])

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return runs ?? []
    return (runs ?? []).filter((r) =>
      `${r.label ?? ''} ${r.prompt} ${r.model_ids.join(' ')}`.toLowerCase().includes(q),
    )
  }, [runs, query])

  if (error) return <div className="error-box">{error}</div>
  if (runs === null)
    return (
      <div>
        <h2>What We're Learning</h2>
        <div className="glass-panel"><div className="skeleton" style={{ height: 110 }} /></div>
        <div className="glass-panel"><div className="skeleton" style={{ height: 110 }} /></div>
      </div>
    )

  return (
    <div>
      <h2>What We're Learning</h2>
      <p className="muted">
        Every experiment you've run — what was tried, on which models, with
        which settings, and what won. Open any card to revisit the full
        comparison. Aggregate trends live under{' '}
        <Link to="/insights">Insights</Link>.
      </p>

      {runs.length > 0 && (
        <div className="model-picker-bar">
          <input
            type="text"
            placeholder="Search prompts, labels, models…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Search history"
          />
          <span className="muted small">{shown.length} of {runs.length} experiments</span>
        </div>
      )}

      {runs.length === 0 ? (
        <div className="info-box">
          Nothing here yet — <Link to="/">explore models</Link> or run a{' '}
          <Link to="/recipes">recipe</Link> and your experiments will collect here.
        </div>
      ) : shown.length === 0 ? (
        <div className="info-box">No experiments match “{query}”.</div>
      ) : (
        <div className="history-grid">
          {shown.map((r) => (
            <HistoryCard
              key={r.id}
              run={r}
              archetype={archetypes.find((a) => a.id === r.archetype_id)}
              models={models}
            />
          ))}
        </div>
      )}
    </div>
  )
}
