import { useState } from 'react'
import type { ModelSpec, ResponseDetail } from '../types'
import ResponseProfileBadges from './ResponseProfileBadges'
import TechnicalDetailsDrawer from './TechnicalDetailsDrawer'
import MetricExplanation from './MetricExplanation'

const fmt = (v: number | null, digits = 2, suffix = '') =>
  v === null || v === undefined ? 'n/a' : v.toFixed(digits) + suffix

interface Props {
  detail: ResponseDetail
  label: string
  spec?: ModelSpec
  badges?: string[]
  runConfig?: Record<string, unknown>
  isWinner: boolean
  onRate: (kind: string, notes?: string) => Promise<void>
}

export default function ResponseCard({ detail, label, spec, badges = [], runConfig = {}, isWinner, onRate }: Props) {
  const { response: r, scores, ratings } = detail
  const [note, setNote] = useState(ratings.find((x) => x.kind === 'note')?.notes ?? '')
  const [busy, setBusy] = useState(false)
  const thumb = ratings.find((x) => x.kind.startsWith('thumbs'))?.kind

  const detScores = scores.filter((s) => s.evaluator.startsWith('deterministic.'))
  const judgeScores = scores.filter((s) => s.evaluator.startsWith('judge.'))

  const rate = async (kind: string, notes?: string) => {
    setBusy(true)
    try {
      await onRate(kind, notes)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="panel response-card rise-in">
      <h3>
        {label} {isWinner && <span className="badge completed">★ winner</span>}
      </h3>
      {spec?.description && <div className="muted small">{spec.description}</div>}
      <ResponseProfileBadges badges={badges} />
      {r.error ? (
        <div className="error-box">{r.error}</div>
      ) : (
        <pre>{r.content ?? '(empty)'}</pre>
      )}
      {r.reasoning_content && (
        <details>
          <summary>reasoning (hidden from scoring)</summary>
          <pre>{r.reasoning_content.slice(0, 4000)}</pre>
        </details>
      )}
      <div className="metrics">
        <span>
          latency <MetricExplanation termKey="latency" /> <b>{fmt(r.latency_s)}s</b>
        </span>
        <span>
          ttft <MetricExplanation termKey="ttft" /> <b>{r.ttft_s === null ? 'n/a' : fmt(r.ttft_s) + 's'}</b>
        </span>
        <span>
          tokens <MetricExplanation termKey="tokens" /> <b>{r.prompt_tokens ?? '?'}/{r.completion_tokens ?? '?'}</b> (in/out)
        </span>
        <span>
          finish <MetricExplanation termKey="finish_reason" /> <b>{r.finish_reason ?? 'n/a'}</b>
        </span>
        <span>
          cost <MetricExplanation termKey="cost" /> <b>{r.estimated_cost_usd === null ? 'n/a' : '$' + r.estimated_cost_usd.toFixed(5)}</b>
        </span>
        <span>
          retries <b>{r.retry_count}</b>
        </span>
      </div>
      {detScores.length > 0 && (
        <div className="small" style={{ marginTop: 8 }}>
          <div className="muted">checks <MetricExplanation termKey="det_scores" /></div>
          {detScores.map((s) => (
            <div key={s.id} title={s.details}>
              {s.evaluator.replace('deterministic.', '')}:{' '}
              <b style={{ color: s.passed ? 'var(--ok)' : 'var(--err)' }}>{s.score}</b>
            </div>
          ))}
        </div>
      )}
      {judgeScores.length > 0 && (
        <div className="small" style={{ marginTop: 8 }}>
          <div className="muted">judge scores <MetricExplanation termKey="judge_scores" /></div>
          {judgeScores.map((s) => (
            <div key={s.id} title={s.details}>
              {s.evaluator.replace('judge.', '')}: <b>{s.score}</b>
            </div>
          ))}
          {judgeScores.find((s) => s.evaluator === 'judge.overall_quality')?.details && (
            <div className="muted" style={{ marginTop: 4 }}>
              “{judgeScores.find((s) => s.evaluator === 'judge.overall_quality')!.details}”
            </div>
          )}
        </div>
      )}
      {Object.keys(r.fireworks_headers).length > 0 && (
        <TechnicalDetailsDrawer response={r} runConfig={runConfig} />
      )}
      {r.id !== null && (
        <div className="vote-row">
          <button
            className={thumb === 'thumbs_up' ? 'toggled' : ''}
            disabled={busy}
            onClick={() => rate('thumbs_up')}
          >
            👍
          </button>
          <button
            className={thumb === 'thumbs_down' ? 'toggled' : ''}
            disabled={busy}
            onClick={() => rate('thumbs_down')}
          >
            👎
          </button>
          <button disabled={busy || isWinner || !!r.error} onClick={() => rate('winner')}>
            ★ winner
          </button>
          <input
            type="text"
            placeholder="note…"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            style={{ flex: 1, minWidth: 120 }}
          />
          <button disabled={busy || !note.trim()} onClick={() => rate('note', note)}>
            Save note
          </button>
        </div>
      )}
    </div>
  )
}
