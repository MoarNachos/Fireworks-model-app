import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import type { RunDetail, RunStatus } from '../types'
import { useRunDetail } from '../hooks/useRunDetail'

interface Props {
  parent: RunDetail
  labelOf: (modelId: string) => string
}

function num(v: unknown): number | null {
  return typeof v === 'number' ? v : null
}

/** Side-by-side "before" for one rerun: original answer vs. new answer,
 *  with the changed settings highlighted. */
function RerunCompare({ parent, rerunId, labelOf }: Props & { rerunId: number }) {
  const { detail } = useRunDetail(rerunId)
  const child = detail?.responses[0]?.response
  const original = parent.responses.find(
    (d) => d.response.model_id === child?.model_id,
  )?.response

  if (!detail) return <div className="skeleton" style={{ height: 120 }} />
  const cfg = detail.run.config
  const parentCfg = parent.run.config
  const changed = (['temperature', 'top_p', 'max_tokens'] as const).filter(
    (k) => (cfg[k] ?? null) !== (parentCfg[k] ?? null),
  )

  return (
    <div className="rerun-block rise-in">
      <div className="muted small">
        {child ? labelOf(child.model_id) : '…'} · rerun #{rerunId}{' '}
        <span className={`badge ${detail.run.status}`}>{detail.run.status}</span>
      </div>
      <div className="small" style={{ margin: '4px 0 10px' }}>
        What changed:{' '}
        {changed.length === 0 ? (
          <span className="muted">nothing — same settings as the original</span>
        ) : (
          changed.map((k) => (
            <span key={k} className="change-chip">
              {k.replace('_', ' ')}: {String(parentCfg[k] ?? 'default')} →{' '}
              <b>{String(cfg[k] ?? 'default')}</b>
            </span>
          ))
        )}
      </div>
      <div className="row">
        <div className="glass-panel rerun-cell">
          <div className="muted small">Before</div>
          {original?.error ? (
            <div className="error-box small">{original.error}</div>
          ) : (
            <pre className="prompt-display small">{original?.content ?? '(no original response)'}</pre>
          )}
          {original?.latency_s != null && (
            <div className="muted small">{original.latency_s.toFixed(2)}s · {original.completion_tokens ?? '?'} tokens out</div>
          )}
        </div>
        <div className="glass-panel rerun-cell">
          <div className="muted small">After</div>
          {detail.run.status === 'pending' || detail.run.status === 'running' ? (
            <div className="info-box"><span className="spinner" /> Generating…</div>
          ) : child?.error ? (
            <div className="error-box small">{child.error}</div>
          ) : (
            <pre className="prompt-display small">{child?.content ?? '(empty)'}</pre>
          )}
          {child?.latency_s != null && (
            <div className="muted small">{child.latency_s.toFixed(2)}s · {child.completion_tokens ?? '?'} tokens out</div>
          )}
        </div>
      </div>
    </div>
  )
}

/**
 * "What changed?" — pick one model, nudge one setting, rerun just that
 * model, and compare the two answers side by side.
 */
export default function WhatChangedPanel({ parent, labelOf }: Props) {
  const modelIds = parent.run.model_ids
  const parentCfg = parent.run.config
  const [modelId, setModelId] = useState(modelIds[0] ?? '')
  const [temperature, setTemperature] = useState(num(parentCfg.temperature) ?? 0.6)
  const [topP, setTopP] = useState<number | null>(num(parentCfg.top_p))
  const [maxTokens, setMaxTokens] = useState(num(parentCfg.max_tokens) ?? 8192)
  const [rerunIds, setRerunIds] = useState<number[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.listReruns(parent.run.id)
      .then((runs: RunStatus[]) => setRerunIds(runs.map((r) => r.id).reverse()))
      .catch(() => {})
  }, [parent.run.id])

  const changedCount = useMemo(() => {
    let n = 0
    if (temperature !== (num(parentCfg.temperature) ?? 0.6)) n++
    if (topP !== num(parentCfg.top_p)) n++
    if (maxTokens !== (num(parentCfg.max_tokens) ?? 8192)) n++
    return n
  }, [temperature, topP, maxTokens, parentCfg])

  const run = async () => {
    setBusy(true)
    setError(null)
    try {
      const status = await api.rerun(parent.run.id, {
        model_id: modelId,
        temperature,
        top_p: topP,
        max_tokens: maxTokens,
      })
      setRerunIds((ids) => [...ids, status.id])
    } catch (e) {
      setError(String(e))
    } finally {
      setBusy(false)
    }
  }

  if (parent.run.kind !== 'compare' || parent.run.status !== 'completed') return null

  return (
    <div className="glass-panel">
      <h3>What changed?</h3>
      <p className="muted small">
        Rerun one model with different settings and compare the two answers
        side by side — the fastest way to feel what a parameter actually does.
      </p>
      {error && <div className="error-box">{error}</div>}
      <div className="row" style={{ alignItems: 'end' }}>
        <div>
          <label>Model</label>
          <select value={modelId} onChange={(e) => setModelId(e.target.value)}>
            {modelIds.map((id) => (
              <option key={id} value={id}>{labelOf(id)}</option>
            ))}
          </select>
        </div>
        <div>
          <label>Temperature — {temperature.toFixed(2)}</label>
          <input
            type="range" min={0} max={2} step={0.05}
            value={temperature}
            onChange={(e) => setTemperature(parseFloat(e.target.value))}
          />
        </div>
        <div>
          <label>Top-p — {topP === null ? 'default' : topP.toFixed(2)}</label>
          <div className="param-inline">
            <input
              type="range" min={0.05} max={1} step={0.05}
              value={topP ?? 1}
              disabled={topP === null}
              onChange={(e) => setTopP(parseFloat(e.target.value))}
            />
            <button type="button" className="small-btn" onClick={() => setTopP(topP === null ? 0.9 : null)}>
              {topP === null ? 'Enable' : 'Default'}
            </button>
          </div>
        </div>
        <div>
          <label>Max tokens</label>
          <input
            type="number" min={1} value={maxTokens}
            onChange={(e) => setMaxTokens(Math.max(1, parseInt(e.target.value) || 1))}
          />
        </div>
        <div>
          <button className="primary" disabled={busy} onClick={run}>
            {busy ? 'Starting…' : changedCount === 0 ? 'Rerun (no changes)' : `Rerun with ${changedCount} change${changedCount === 1 ? '' : 's'}`}
          </button>
        </div>
      </div>

      {rerunIds.map((rid) => (
        <RerunCompare key={rid} parent={parent} rerunId={rid} labelOf={labelOf} />
      ))}
    </div>
  )
}
