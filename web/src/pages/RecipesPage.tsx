import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import type { ModelSpec, Recipe } from '../types'
import RecipeCard from '../components/RecipeCard'
import ModelSelector from '../components/ModelSelector'

/** Curated, runnable application recipes — the scripted demo paths. */
export default function RecipesPage() {
  const navigate = useNavigate()
  const [recipes, setRecipes] = useState<Recipe[] | null>(null)
  const [models, setModels] = useState<ModelSpec[]>([])
  const [error, setError] = useState<string | null>(null)
  const [openId, setOpenId] = useState<string | null>(null)
  const [selected, setSelected] = useState<string[]>([])
  const [judgeModel, setJudgeModel] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    Promise.all([api.recipes(), api.models()])
      .then(([r, m]) => {
        setRecipes(r)
        setModels(m)
        setSelected(m.slice(0, 2).map((x) => x.id))
      })
      .catch((e) => setError(String(e)))
  }, [])

  const open = useMemo(() => recipes?.find((r) => r.id === openId) ?? null, [recipes, openId])

  const run = async () => {
    if (!open || selected.length < 1) return
    setBusy(true)
    setError(null)
    try {
      const status = await api.runRecipe(open.id, selected, judgeModel || undefined)
      navigate(`/compare/${status.id}`)
    } catch (e) {
      setError(String(e))
      setBusy(false)
    }
  }

  if (error && !recipes) return <div className="error-box">{error}</div>
  if (!recipes)
    return (
      <div>
        <h2>Recipes</h2>
        <div className="glass-panel"><div className="skeleton" style={{ height: 130 }} /></div>
        <div className="glass-panel"><div className="skeleton" style={{ height: 130 }} /></div>
      </div>
    )

  return (
    <div>
      <h2>Recipes</h2>
      <p className="muted">
        Curated application scenarios, ready to run. Each one seeds a real
        scenario with objective checks — you pick the models, Fireworks does
        the rest. Example content is ours; every result is a live model answer.
      </p>
      {error && <div className="error-box">{error}</div>}

      <div className="recipe-grid">
        {recipes.map((r) => (
          <RecipeCard key={r.id} recipe={r} active={openId === r.id} onOpen={setOpenId} />
        ))}
      </div>

      {open && (
        <div className="glass-panel strong rise-in">
          <h3>{open.icon} {open.name}</h3>
          <div className="row">
            <div>
              <div className="muted small">The scenario</div>
              <pre className="prompt-display small">{open.example_prompt}</pre>
              <div className="muted small">System instruction</div>
              <pre className="prompt-display small">{open.system_instruction}</pre>
            </div>
            <div>
              <div className="muted small">Why this scenario is useful</div>
              <p className="small">{open.why_useful}</p>
              <div className="muted small">What we're evaluating</div>
              <ul className="small">
                {open.qualities_evaluated.map((q) => <li key={q}>{q}</li>)}
              </ul>
              <div className="muted small">Suggested model types</div>
              <div className="tag-row">
                {open.suggested_model_categories.map((c) => (
                  <span key={c} className="tag">{c}</span>
                ))}
              </div>
            </div>
          </div>

          <div className="row" style={{ marginTop: 12 }}>
            <div>
              <label>Models to run (1–4)</label>
              <ModelSelector models={models} selected={selected} onChange={setSelected} />
            </div>
            <div>
              <label>Judge model (optional)</label>
              <select value={judgeModel} onChange={(e) => setJudgeModel(e.target.value)}>
                <option value="">No judge</option>
                {models.map((m) => (
                  <option key={m.id} value={m.id}>{m.label}</option>
                ))}
              </select>
              <div className="muted small" style={{ marginTop: 8 }}>
                Runs with the recipe's recommended settings: temperature{' '}
                {open.recommended_params.temperature ?? 'default'}, max tokens{' '}
                {open.recommended_params.max_tokens ?? 'default'}.
              </div>
              <button
                className="primary"
                style={{ marginTop: 10 }}
                disabled={busy || selected.length < 1}
                onClick={run}
              >
                {busy ? 'Starting…' : `Run recipe on ${selected.length} model${selected.length === 1 ? '' : 's'} ⚡`}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
