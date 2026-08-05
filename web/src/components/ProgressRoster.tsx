import { useEffect, useState } from 'react'
import type { RunDetail } from '../types'

interface Props {
  detail: RunDetail
  labelOf: (modelId: string) => string
}

function useElapsedSeconds(active: boolean, startedAt: string | null): number {
  const [elapsed, setElapsed] = useState(0)
  useEffect(() => {
    if (!active) return
    const start = startedAt ? new Date(startedAt).getTime() : Date.now()
    const tick = () => setElapsed(Math.max(0, (Date.now() - start) / 1000))
    tick()
    const t = setInterval(tick, 250)
    return () => clearInterval(t)
  }, [active, startedAt])
  return elapsed
}

/**
 * Live per-model progress while a comparison runs: who's still generating,
 * who finished, who errored — evidence that several Fireworks models are
 * really being called in parallel.
 */
export default function ProgressRoster({ detail, labelOf }: Props) {
  const active = detail.run.status === 'pending' || detail.run.status === 'running'
  const elapsed = useElapsedSeconds(active, detail.run.created_at)
  const byModel = new Map(detail.responses.map((d) => [d.response.model_id, d.response]))

  return (
    <div className="glass-panel progress-roster">
      <div className="progress-head">
        <div>
          {active ? (
            <>
              <span className="spinner" aria-hidden="true" />
              <b>Running on Fireworks Serverless…</b>{' '}
              <span className="muted">
                {detail.run.responses_completed}/{detail.run.responses_total} models answered
              </span>
            </>
          ) : (
            <b>
              {detail.run.responses_completed}/{detail.run.responses_total} models answered
            </b>
          )}
        </div>
        {active && <span className="muted small">{elapsed.toFixed(1)}s elapsed</span>}
      </div>
      <div className="progress-models">
        {detail.run.model_ids.map((id) => {
          const r = byModel.get(id)
          const state = !r ? 'generating' : r.error ? 'error' : 'done'
          return (
            <div key={id} className={`progress-model ${state}`}>
              <span className="progress-state-icon" aria-hidden="true">
                {state === 'generating' ? <span className="spinner" /> : state === 'done' ? '✓' : '✕'}
              </span>
              <span className="progress-model-name">{labelOf(id)}</span>
              <span className="muted small">
                {state === 'generating'
                  ? 'generating…'
                  : state === 'error'
                    ? 'error'
                    : `${r!.latency_s?.toFixed(2) ?? '?'}s`}
              </span>
            </div>
          )
        })}
      </div>
      {active && (
        <div className="muted small" style={{ marginTop: 8 }}>
          Each model is called independently — a slow or failing model never blocks the others.
        </div>
      )}
    </div>
  )
}
