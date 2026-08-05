import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import ModelSelector from '../components/ModelSelector'
import type { ModelSpec } from '../types'

export default function ComposePage() {
  const navigate = useNavigate()
  const [models, setModels] = useState<ModelSpec[]>([])
  const [selected, setSelected] = useState<string[]>([])
  const [prompt, setPrompt] = useState('')
  const [systemPrompt, setSystemPrompt] = useState('')
  const [temperature, setTemperature] = useState(0.6)
  const [maxTokens, setMaxTokens] = useState(8192)
  const [timeoutS, setTimeoutS] = useState(120)
  const [judgeModel, setJudgeModel] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .models()
      .then((ms) => {
        setModels(ms)
        setSelected(ms.slice(0, 2).map((m) => m.id))
      })
      .catch((e) => setError(String(e)))
  }, [])

  const run = async () => {
    setError(null)
    if (!prompt.trim()) return setError('Enter a prompt first.')
    if (selected.length < 2) return setError('Select at least 2 models.')
    setBusy(true)
    try {
      const status = await api.createRun({
        kind: 'compare',
        prompt,
        system_prompt: systemPrompt.trim() || null,
        model_ids: selected,
        temperature,
        max_tokens: maxTokens,
        timeout_s: timeoutS,
        judge_model_id: judgeModel || null,
      })
      navigate(`/runs/${status.id}`)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
      setBusy(false)
    }
  }

  return (
    <div>
      <h2>Compose &amp; Run</h2>
      {error && <div className="error-box">{error}</div>}
      <div className="row">
        <div>
          <div className="panel">
            <label>Prompt</label>
            <textarea
              rows={7}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Ask every selected model the same thing…"
            />
            <label>System prompt (optional)</label>
            <textarea
              rows={2}
              value={systemPrompt}
              onChange={(e) => setSystemPrompt(e.target.value)}
            />
          </div>
          <div className="panel">
            <div className="row">
              <div>
                <label>Temperature — {temperature.toFixed(2)}</label>
                <input
                  type="range"
                  min={0}
                  max={2}
                  step={0.05}
                  value={temperature}
                  onChange={(e) => setTemperature(Number(e.target.value))}
                  style={{ width: '100%' }}
                />
              </div>
              <div>
                <label>Max tokens</label>
                <input
                  type="number"
                  value={maxTokens}
                  onChange={(e) => setMaxTokens(Number(e.target.value))}
                />
                <div className="muted small">
                  Reasoning models (K3) spend tokens on hidden thinking — budget generously.
                </div>
              </div>
              <div>
                <label>Timeout (s)</label>
                <input
                  type="number"
                  value={timeoutS}
                  onChange={(e) => setTimeoutS(Number(e.target.value))}
                />
              </div>
            </div>
          </div>
        </div>
        <div style={{ maxWidth: 320 }}>
          <div className="panel">
            <label>Models (2–4)</label>
            <ModelSelector models={models} selected={selected} onChange={setSelected} />
            <label>LLM judge after run (optional, costs tokens)</label>
            <select value={judgeModel} onChange={(e) => setJudgeModel(e.target.value)}>
              <option value="">No judge</option>
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label}
                </option>
              ))}
            </select>
            <div style={{ marginTop: 18 }}>
              <button className="primary" onClick={run} disabled={busy} style={{ width: '100%' }}>
                {busy ? 'Starting…' : 'Run comparison'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
