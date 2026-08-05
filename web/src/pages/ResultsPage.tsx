import { useCallback, useEffect, useState } from 'react'
import { api, exportUrl } from '../api'
import TrendChart from '../components/TrendChart'
import type { AggregateResults, ModelSpec, TrendPoint } from '../types'

const METRICS: { key: string; label: string }[] = [
  { key: 'mean_latency_s', label: 'Mean latency (s)' },
  { key: 'det_score', label: 'Deterministic score (0–10)' },
  { key: 'judge_score', label: 'Judge score (0–10)' },
  { key: 'cost_usd', label: 'Cost per day ($)' },
  { key: 'error_rate', label: 'Error rate' },
]

const show = (v: number | null, digits = 2) => (v === null ? '—' : v.toFixed(digits))

export default function ResultsPage() {
  const [models, setModels] = useState<ModelSpec[]>([])
  const [categories, setCategories] = useState<string[]>([])
  const [category, setCategory] = useState('')
  const [modelId, setModelId] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [metric, setMetric] = useState('mean_latency_s')
  const [agg, setAgg] = useState<AggregateResults | null>(null)
  const [points, setPoints] = useState<TrendPoint[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.models().then(setModels).catch(() => {})
    api.categories().then(setCategories).catch(() => {})
  }, [])

  const filters: Record<string, string> = {
    categories: category,
    model_ids: modelId,
    date_from: dateFrom,
    date_to: dateTo,
  }

  const refresh = useCallback(async () => {
    setError(null)
    try {
      const [a, t] = await Promise.all([
        api.aggregate(filters),
        api.trends(metric, modelId ? [modelId] : undefined),
      ])
      setAgg(a)
      setPoints(t)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category, modelId, dateFrom, dateTo, metric])

  useEffect(() => {
    refresh()
  }, [refresh])

  const labelOf = (id: string) =>
    models.find((m) => m.id === id)?.label ?? id.split('/').pop() ?? id

  return (
    <div>
      <h2>Insights</h2>
      <p className="muted">
        The aggregate view of everything you've tried: per-model tendencies
        across all saved comparisons — speed, cost, error rates, check and
        judge scores, and how often each model wins your vote.
      </p>
      {error && <div className="error-box">{error}</div>}

      <div className="filters">
        <div>
          <label>Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label>Model</label>
          <select value={modelId} onChange={(e) => setModelId(e.target.value)}>
            <option value="">All</option>
            {models.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label>From</label>
          <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
        </div>
        <div>
          <label>To</label>
          <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </div>
        <div>
          <label>&nbsp;</label>
          <div style={{ display: 'flex', gap: 8 }}>
            <a href={exportUrl('csv', filters)} download>
              <button>CSV</button>
            </a>
            <a href={exportUrl('jsonl', filters)} download>
              <button>JSONL</button>
            </a>
          </div>
        </div>
      </div>

      <div className="panel">
        <h3>
          Aggregate by model{' '}
          <span className="muted small">
            ({agg?.total_runs ?? 0} runs, {agg?.total_responses ?? 0} responses)
          </span>
        </h3>
        {!agg || agg.models.length === 0 ? (
          <div className="info-box">No results match these filters.</div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table>
              <thead>
                <tr>
                  <th>model</th>
                  <th>resp</th>
                  <th>err%</th>
                  <th>mean lat</th>
                  <th>median lat</th>
                  <th>ttft</th>
                  <th>tok in/out</th>
                  <th>cost</th>
                  <th>det</th>
                  <th>judge</th>
                  <th>win rate</th>
                </tr>
              </thead>
              <tbody>
                {agg.models.map((m) => (
                  <tr key={m.model_id}>
                    <td>{labelOf(m.model_id)}</td>
                    <td>{m.responses}</td>
                    <td>{m.error_rate === null ? '—' : (m.error_rate * 100).toFixed(0) + '%'}</td>
                    <td>{show(m.mean_latency_s)}s</td>
                    <td>{show(m.median_latency_s)}s</td>
                    <td>{show(m.mean_ttft_s)}s</td>
                    <td>
                      {show(m.avg_prompt_tok, 0)}/{show(m.avg_completion_tok, 0)}
                    </td>
                    <td>{m.total_cost_usd === null ? '—' : '$' + m.total_cost_usd.toFixed(4)}</td>
                    <td>{show(m.det_score_0_10)}</td>
                    <td>{show(m.judge_score_0_10)}</td>
                    <td>
                      {m.human_win_rate === null ? '—' : (m.human_win_rate * 100).toFixed(0) + '%'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="panel">
        <label>Metric</label>
        <select
          value={metric}
          onChange={(e) => setMetric(e.target.value)}
          style={{ maxWidth: 280, marginBottom: 12 }}
        >
          {METRICS.map((m) => (
            <option key={m.key} value={m.key}>
              {m.label}
            </option>
          ))}
        </select>
        <TrendChart
          points={points}
          models={models}
          title={METRICS.find((m) => m.key === metric)?.label ?? metric}
        />
      </div>
    </div>
  )
}
