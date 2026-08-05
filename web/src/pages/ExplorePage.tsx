import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import type { Archetype, ModelSpec } from '../types'
import ArchetypeSelector from '../components/ArchetypeSelector'
import ModelProfiles from '../components/ModelProfiles'
import ParameterLearningPanel from '../components/ParameterLearningPanel'

const STEPS = ['What are you building?', 'Pick your models', 'Prompt & settings'] as const

/** Guided discovery flow: archetype → models → prompt/settings → live compare. */
export default function ExplorePage() {
  const navigate = useNavigate()
  const [step, setStep] = useState(0)
  const [archetypes, setArchetypes] = useState<Archetype[] | null>(null)
  const [models, setModels] = useState<ModelSpec[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [archetypeId, setArchetypeId] = useState<string | null>(null)
  const [selected, setSelected] = useState<string[]>([])
  const [prompt, setPrompt] = useState('')
  const [systemPrompt, setSystemPrompt] = useState('')
  const [temperature, setTemperature] = useState(0.6)
  const [topP, setTopP] = useState<number | null>(null)
  const [maxTokens, setMaxTokens] = useState(8192)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    Promise.all([api.archetypes(), api.models()])
      .then(([a, m]) => {
        setArchetypes(a)
        setModels(m)
      })
      .catch((e) => setError(String(e)))
  }, [])

  const archetype = useMemo(
    () => archetypes?.find((a) => a.id === archetypeId) ?? null,
    [archetypes, archetypeId],
  )

  const run = async () => {
    if (selected.length < 2 || !prompt.trim()) return
    setBusy(true)
    setError(null)
    try {
      const status = await api.createRun({
        kind: 'compare',
        prompt,
        system_prompt: systemPrompt || null,
        model_ids: selected,
        temperature,
        top_p: topP,
        max_tokens: maxTokens,
        archetype_id: archetypeId,
        label: archetype ? `${archetype.name} comparison` : null,
      })
      navigate(`/compare/${status.id}`)
    } catch (e) {
      setError(String(e))
      setBusy(false)
    }
  }

  if (error && !archetypes) return <div className="error-box">{error}</div>
  if (!archetypes || !models)
    return (
      <div>
        <h2>Explore Models</h2>
        <div className="glass-panel"><div className="skeleton" style={{ height: 120 }} /></div>
        <div className="glass-panel"><div className="skeleton" style={{ height: 120 }} /></div>
      </div>
    )

  return (
    <div>
      <h2>Find your model</h2>
      <p className="muted">
        Answer three questions and watch real Fireworks models compete on your
        use case — then get a plain-English read on which one fits.
      </p>

      <div className="step-indicator" aria-label="Progress">
        {STEPS.map((label, i) => (
          <div key={label} className={`step-dot ${i === step ? 'current' : ''} ${i < step ? 'done' : ''}`}>
            <span className="step-num">{i < step ? '✓' : i + 1}</span>
            <span className="step-label">{label}</span>
          </div>
        ))}
      </div>

      {error && <div className="error-box">{error}</div>}

      {step === 0 && (
        <section className="rise-in">
          <ArchetypeSelector archetypes={archetypes} selected={archetypeId} onSelect={setArchetypeId} />
          {archetype && (
            <div className="glass-panel">
              <b>{archetype.icon} {archetype.name}</b>
              <p className="muted">{archetype.description}</p>
              <div className="small muted">What usually matters:</div>
              <ul className="small">
                {archetype.what_matters.map((m) => <li key={m}>{m}</li>)}
              </ul>
            </div>
          )}
          <div className="wizard-nav">
            <Link to="/compose" className="muted small">Skip the guide — quick compare →</Link>
            <button className="primary" disabled={!archetypeId} onClick={() => setStep(1)}>
              Continue
            </button>
          </div>
        </section>
      )}

      {step === 1 && (
        <section className="rise-in">
          <ModelProfiles
            models={models}
            selected={selected}
            onChange={setSelected}
            suggestedCapabilities={archetype?.suggested_capabilities}
          />
          <div className="wizard-nav">
            <button onClick={() => setStep(0)}>Back</button>
            <button className="primary" disabled={selected.length < 2} onClick={() => setStep(2)}>
              Continue with {selected.length} model{selected.length === 1 ? '' : 's'}
            </button>
          </div>
        </section>
      )}

      {step === 2 && (
        <section className="rise-in">
          <div className="glass-panel">
            <label>Your prompt</label>
            <textarea
              rows={6}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder={`Ask something a ${archetype?.name.toLowerCase() ?? 'app'} would actually handle…`}
            />
            <ParameterLearningPanel
              temperature={temperature}
              onTemperature={setTemperature}
              topP={topP}
              onTopP={setTopP}
              maxTokens={maxTokens}
              onMaxTokens={setMaxTokens}
              systemPrompt={systemPrompt}
              onSystemPrompt={setSystemPrompt}
            />
          </div>
          <div className="wizard-nav">
            <button onClick={() => setStep(1)}>Back</button>
            <button
              className="primary"
              disabled={busy || !prompt.trim()}
              onClick={run}
            >
              {busy ? 'Starting…' : `Run ${selected.length} models on Fireworks ⚡`}
            </button>
          </div>
        </section>
      )}
    </div>
  )
}
