import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import type { ModelSpec } from '../types'
import { formatContextWindow, formatPricePerMtok } from '../lib/format'

/** Browsable catalog: every model as a profile, not just an ID. */
export default function ModelCatalogPage() {
  const [models, setModels] = useState<ModelSpec[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [provider, setProvider] = useState('')
  const [capability, setCapability] = useState('')

  useEffect(() => {
    api.models().then(setModels).catch((e) => setError(String(e)))
  }, [])

  const providers = useMemo(
    () => [...new Set((models ?? []).map((m) => m.provider).filter(Boolean))].sort(),
    [models],
  )
  const capabilities = useMemo(
    () => [...new Set((models ?? []).flatMap((m) => m.capabilities))].sort(),
    [models],
  )

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase()
    return (models ?? []).filter((m) => {
      if (provider && m.provider !== provider) return false
      if (capability && !m.capabilities.includes(capability)) return false
      if (q && !`${m.label} ${m.family} ${m.description}`.toLowerCase().includes(q))
        return false
      return true
    })
  }, [models, query, provider, capability])

  if (error) return <div className="error-box">{error}</div>
  if (!models) return <div className="info-box">Loading model catalog…</div>

  return (
    <div>
      <h2>Model Catalog</h2>
      <p className="muted">
        Every model you can run, as a profile — what it's good at, what it
        trades off, and what it costs. Profile data comes from{' '}
        <code>models.json</code>; fields we haven't verified are shown as
        unknown rather than invented.
      </p>

      <div className="filters">
        <div>
          <label>Search</label>
          <input
            type="text"
            value={query}
            placeholder="name, family, keyword…"
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <div>
          <label>Provider</label>
          <select value={provider} onChange={(e) => setProvider(e.target.value)}>
            <option value="">All providers</option>
            {providers.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
        </div>
        <div>
          <label>Capability</label>
          <select value={capability} onChange={(e) => setCapability(e.target.value)}>
            <option value="">All capabilities</option>
            {capabilities.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
      </div>

      {shown.length === 0 && <div className="info-box">No models match these filters.</div>}

      <div className="cards model-catalog">
        {shown.map((m) => (
          <div key={m.id} className="panel model-card">
            <div className="model-card-head">
              <div>
                <h3>{m.label}</h3>
                <div className="muted small">
                  {[m.provider, m.family].filter(Boolean).join(' · ') || 'Provider unknown'}
                </div>
              </div>
              <span className="badge running">
                {formatContextWindow(m.context_window)} context
              </span>
            </div>

            {m.description ? (
              <p>{m.description}</p>
            ) : (
              <p className="muted">Profile coming soon — description not yet verified.</p>
            )}

            {m.capabilities.length > 0 && (
              <div className="tag-row">
                {m.capabilities.map((c) => (
                  <span key={c} className="tag">{c}</span>
                ))}
              </div>
            )}

            {m.strengths.length > 0 && (
              <div className="model-facts">
                <b>Strengths</b>
                <ul>{m.strengths.map((s) => <li key={s}>{s}</li>)}</ul>
              </div>
            )}
            {m.tradeoffs.length > 0 && (
              <div className="model-facts">
                <b>Tradeoffs</b>
                <ul>{m.tradeoffs.map((t) => <li key={t}>{t}</li>)}</ul>
              </div>
            )}

            <div className="model-card-foot muted small">
              <span>
                {formatPricePerMtok(m.input_usd_per_mtok)} in ·{' '}
                {formatPricePerMtok(m.output_usd_per_mtok)} out /1M tok
                {!m.pricing_verified && (m.input_usd_per_mtok != null || m.output_usd_per_mtok != null) &&
                  ' (unverified)'}
              </span>
              <code>{m.id}</code>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
