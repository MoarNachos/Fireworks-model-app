import { useEffect, useState } from 'react'
import { api } from '../api'
import type { RecommendationResult } from '../types'

interface Props {
  runId: number
  refreshKey?: unknown   // bump to refetch (e.g. after judge scores arrive)
}

/** Step 5: which model fit this comparison, why, and what you'd trade off. */
export default function RecommendationSummary({ runId, refreshKey }: Props) {
  const [rec, setRec] = useState<RecommendationResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.recommendation(runId).then(setRec).catch((e) => setError(String(e)))
  }, [runId, refreshKey])

  if (error) return null
  if (!rec) return <div className="glass-panel"><div className="skeleton" style={{ height: 140 }} /></div>
  if (rec.insufficient_data || !rec.best_fit) {
    return (
      <div className="glass-panel">
        <h3>Fit summary</h3>
        <div className="info-box">
          Not enough successful responses to form a recommendation for this run.
        </div>
      </div>
    )
  }

  const { best_fit: best } = rec

  return (
    <div className="glass-panel strong recommendation rise-in">
      <h3>
        {rec.archetype_name
          ? `Best fit for ${rec.archetype_name}`
          : 'Best fit for this comparison'}
      </h3>

      <div className="rec-best">
        <div className="rec-best-head">
          <span className="rec-trophy" aria-hidden="true">🏆</span>
          <div>
            <b className="rec-model-name">{best.label}</b>
            <div className="muted small">fit score {best.fit_score.toFixed(1)}/10 (heuristic)</div>
          </div>
        </div>
        {best.reasons.length > 0 && (
          <ul className="rec-list">
            {best.reasons.map((r) => <li key={r}>Why it led: {r}</li>)}
          </ul>
        )}
        {best.caveats.length > 0 && (
          <ul className="rec-list muted">
            {best.caveats.map((c) => <li key={c}>Keep in mind: {c}</li>)}
          </ul>
        )}
      </div>

      {rec.alternatives.length > 0 && (
        <div className="rec-section">
          <div className="rec-section-title">Alternatives worth considering</div>
          {rec.alternatives.map((alt) => (
            <div key={alt.model_id} className="rec-alt">
              <b>{alt.label}</b>
              <span className="muted small"> · fit {alt.fit_score.toFixed(1)}/10</span>
              {alt.prefer_when && (
                <span className="tag" style={{ marginLeft: 8 }}>prefer {alt.prefer_when}</span>
              )}
              {alt.reasons.length > 0 && (
                <div className="muted small">{alt.reasons.join('; ')}</div>
              )}
            </div>
          ))}
        </div>
      )}

      {rec.tradeoffs.length > 0 && (
        <div className="rec-section">
          <div className="rec-section-title">Tradeoffs</div>
          <ul className="rec-list">
            {rec.tradeoffs.map((t) => <li key={t}>{t}</li>)}
          </ul>
        </div>
      )}

      {rec.human_winner_model_id && (
        <div className="info-box">
          Your pick: <b>{rec.human_winner_model_id.split('/').pop()}</b> — your vote is saved with
          this comparison and feeds "What We're Learning".
        </div>
      )}

      <div className="rec-section">
        <div className="rec-section-title">Before you decide for production</div>
        <ul className="rec-list">
          {rec.testing_checklist.map((t) => <li key={t}>{t}</li>)}
        </ul>
      </div>

      <div className="rec-disclaimer muted small">{rec.disclaimer}</div>
    </div>
  )
}
