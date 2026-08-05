import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import type { Archetype, ModelSpec } from '../types'
import { useRunDetail } from '../hooks/useRunDetail'
import ProgressRoster from '../components/ProgressRoster'
import ResponseCard from '../components/ResponseCard'
import RecommendationSummary from '../components/RecommendationSummary'
import WhatChangedPanel from '../components/WhatChangedPanel'

/** The comparison view: live progress, responses side by side, human votes,
 *  judge on demand, and (when an archetype is attached) a fit recommendation. */
export default function ComparePage() {
  const { runId } = useParams()
  const id = Number(runId)
  const { detail, error, refresh, startJudgeWatch, watchingJudge } = useRunDetail(id)
  const [models, setModels] = useState<ModelSpec[]>([])
  const [archetypes, setArchetypes] = useState<Archetype[]>([])
  const [judgeModel, setJudgeModel] = useState('')
  const [judgeError, setJudgeError] = useState<string | null>(null)

  useEffect(() => {
    api.models().then(setModels).catch(() => {})
    api.archetypes().then(setArchetypes).catch(() => {})
  }, [])

  const labelOf = useMemo(
    () => (mid: string) =>
      models.find((m) => m.id === mid)?.label ?? mid.split('/').pop() ?? mid,
    [models],
  )
  const specOf = (mid: string) => models.find((m) => m.id === mid)

  if (error) return <div className="error-box">{error}</div>
  if (!detail)
    return (
      <div>
        <div className="glass-panel"><div className="skeleton" style={{ height: 90 }} /></div>
        <div className="glass-panel"><div className="skeleton" style={{ height: 220 }} /></div>
      </div>
    )

  const { run, responses, badges } = detail
  const archetype = archetypes.find((a) => a.id === run.archetype_id)
  const winnerIds = new Set(
    responses.flatMap((d) => d.ratings.filter((r) => r.kind === 'winner').map(() => d.response.id)),
  )
  const hasJudgeScores = responses.some((d) =>
    d.scores.some((s) => s.evaluator.startsWith('judge.')))

  const rate = async (responseId: number, kind: string, notes?: string) => {
    await api.rate(responseId, kind, notes ?? '')
    await refresh()
  }

  const triggerJudge = async () => {
    if (!judgeModel) return
    setJudgeError(null)
    try {
      await api.judge(id, judgeModel)
      startJudgeWatch()
    } catch (e) {
      setJudgeError(String(e))
    }
  }

  return (
    <div>
      <div className="compare-header">
        <div>
          <Link to="/history" className="muted small">← What We're Learning</Link>
          <h2>
            {run.label ?? `Comparison #${run.id}`}{' '}
            <span className={`badge ${run.status}`}>{run.status}</span>
          </h2>
          {archetype && (
            <div className="muted">
              {archetype.icon} Built for: <b>{archetype.name}</b>
            </div>
          )}
        </div>
      </div>

      {run.error && <div className="error-box">{run.error}</div>}

      <div className="glass-panel">
        <div className="muted small">Prompt</div>
        <pre className="prompt-display">{run.prompt}</pre>
        {run.system_prompt && (
          <>
            <div className="muted small">System instructions</div>
            <pre className="prompt-display">{run.system_prompt}</pre>
          </>
        )}
        <div className="muted small">
          temperature {String(run.config.temperature ?? 'default')}
          {run.config.top_p != null ? ` · top-p ${String(run.config.top_p)}` : ''}
          {' '}· max tokens {String(run.config.max_tokens ?? 'default')}
        </div>
      </div>

      <ProgressRoster detail={detail} labelOf={labelOf} />

      <div className={`cards compare-grid n-${responses.length}`}>
        {responses.map((d) =>
          d.response.id !== null ? (
            <ResponseCard
              key={d.response.id}
              detail={d}
              label={labelOf(d.response.model_id)}
              spec={specOf(d.response.model_id)}
              badges={badges[String(d.response.id)] ?? []}
              runConfig={run.config}
              isWinner={winnerIds.has(d.response.id)}
              onRate={(kind, notes) => rate(d.response.id!, kind, notes)}
            />
          ) : null,
        )}
      </div>

      {run.status === 'completed' && (
        <WhatChangedPanel parent={detail} labelOf={labelOf} />
      )}

      {run.status === 'completed' && (
        <RecommendationSummary runId={id} refreshKey={hasJudgeScores} />
      )}

      {run.status === 'completed' && (
        <div className="glass-panel">
          <h3>Ask the judge</h3>
          <p className="muted small">
            An optional second opinion: a Fireworks-hosted model grades every
            answer anonymously (A/B/C — it never sees model names), at
            temperature 0, with validated scores. Takes up to a minute.
          </p>
          {judgeError && <div className="error-box">{judgeError}</div>}
          {hasJudgeScores ? (
            <div className="info-box">Judge scores are shown on each response above.</div>
          ) : (
            <div className="row" style={{ alignItems: 'end' }}>
              <div>
                <label>Judge model</label>
                <select value={judgeModel} onChange={(e) => setJudgeModel(e.target.value)}>
                  <option value="">Choose a judge…</option>
                  {models.map((m) => (
                    <option key={m.id} value={m.id}>{m.label}</option>
                  ))}
                </select>
              </div>
              <button onClick={triggerJudge} disabled={!judgeModel || watchingJudge}>
                {watchingJudge ? 'Judging…' : 'Run judge'}
              </button>
            </div>
          )}
          {watchingJudge && (
            <div className="info-box" style={{ marginTop: 10 }}>
              <span className="spinner" /> Judge is grading — scores appear here automatically.
            </div>
          )}
        </div>
      )}
    </div>
  )
}
