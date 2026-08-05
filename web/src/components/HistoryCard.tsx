import { useNavigate } from 'react-router-dom'
import type { Archetype, ModelSpec, RunStatus } from '../types'
import { shortModelId } from '../lib/format'

interface Props {
  run: RunStatus
  archetype?: Archetype
  models: ModelSpec[]
}

/** One experiment in "What We're Learning": what was tried, with which
 *  models and settings, and who won. */
export default function HistoryCard({ run, archetype, models }: Props) {
  const navigate = useNavigate()
  const labelOf = (id: string) => models.find((m) => m.id === id)?.label ?? shortModelId(id)

  return (
    <button
      type="button"
      className="glass-panel history-card"
      onClick={() => navigate(`/compare/${run.id}`)}
    >
      <div className="history-card-head">
        <div>
          <b>{run.label ?? (run.prompt ? run.prompt.slice(0, 70) : `Run #${run.id}`)}</b>
          {run.label && run.prompt && (
            <div className="muted small">{run.prompt.slice(0, 70)}</div>
          )}
        </div>
        <span className={`badge ${run.status}`}>{run.status}</span>
      </div>

      <div className="tag-row" style={{ marginTop: 8 }}>
        {archetype && (
          <span className="tag">{archetype.icon} {archetype.name}</span>
        )}
        <span className="tag">{run.kind === 'evalset' ? 'recipe / eval set' : 'comparison'}</span>
        <span className="tag">
          temp {String(run.config.temperature ?? 'default')}
          {run.config.top_p != null ? ` · top-p ${String(run.config.top_p)}` : ''}
        </span>
      </div>

      <div className="history-models small">
        {run.model_ids.map((id) => (
          <span
            key={id}
            className={`history-model ${run.winner_model_id === id ? 'winner' : ''}`}
          >
            {run.winner_model_id === id ? '★ ' : ''}{labelOf(id)}
          </span>
        ))}
      </div>

      <div className="muted small history-card-foot">
        {run.winner_model_id
          ? `Winner: ${labelOf(run.winner_model_id)}`
          : run.status === 'completed'
            ? 'No winner picked yet'
            : `${run.responses_completed}/${run.responses_total} answered`}
        {' · '}
        {new Date(run.created_at).toLocaleString()}
      </div>
    </button>
  )
}
