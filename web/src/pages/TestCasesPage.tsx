import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import ModelSelector from '../components/ModelSelector'
import type { ModelSpec, TestCase } from '../types'

const EMPTY: TestCase = {
  id: null,
  name: '',
  category: 'general',
  user_prompt: '',
  system_prompt: null,
  expected_answer: null,
  required_phrases: [],
  forbidden_phrases: [],
  json_schema: null,
  rubric: null,
  min_response_chars: null,
  max_response_chars: null,
}

export default function TestCasesPage() {
  const navigate = useNavigate()
  const [cases, setCases] = useState<TestCase[]>([])
  const [models, setModels] = useState<ModelSpec[]>([])
  const [form, setForm] = useState<TestCase>(EMPTY)
  const [schemaText, setSchemaText] = useState('')
  const [selectedCases, setSelectedCases] = useState<number[]>([])
  const [selectedModels, setSelectedModels] = useState<string[]>([])
  const [judgeModel, setJudgeModel] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const load = async () => {
    setCases(await api.listTestCases())
  }
  useEffect(() => {
    load().catch((e) => setError(String(e)))
    api.models().then((ms) => {
      setModels(ms)
      setSelectedModels(ms.slice(0, 1).map((m) => m.id))
    }).catch(() => {})
  }, [])

  const edit = (tc: TestCase) => {
    setForm({ ...tc })
    setSchemaText(tc.json_schema ? JSON.stringify(tc.json_schema, null, 2) : '')
    setNotice(null)
  }

  const save = async () => {
    setError(null)
    setNotice(null)
    let schema = null
    if (schemaText.trim()) {
      try {
        schema = JSON.parse(schemaText)
      } catch {
        return setError('JSON schema does not parse.')
      }
    }
    if (!form.name.trim() || !form.user_prompt.trim()) {
      return setError('Name and user prompt are required.')
    }
    try {
      const body = { ...form, json_schema: schema }
      if (form.id === null) await api.createTestCase(body)
      else await api.updateTestCase(body)
      setForm(EMPTY)
      setSchemaText('')
      setNotice('Saved.')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  const remove = async (tc: TestCase) => {
    if (!window.confirm(`Delete test case '${tc.name}'?`)) return
    await api.deleteTestCase(tc.id!)
    if (form.id === tc.id) setForm(EMPTY)
    await load()
  }

  const runSelected = async () => {
    setError(null)
    if (selectedCases.length === 0) return setError('Select at least one test case.')
    if (selectedModels.length === 0) return setError('Select at least one model.')
    try {
      const status = await api.createRun({
        kind: 'evalset',
        model_ids: selectedModels,
        test_case_ids: selectedCases,
        judge_model_id: judgeModel || null,
      })
      navigate(`/runs/${status.id}`)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  const set = (patch: Partial<TestCase>) => setForm((f) => ({ ...f, ...patch }))
  const csv = (s: string) => s.split(',').map((p) => p.trim()).filter(Boolean)

  return (
    <div>
      <h2>Evaluation set</h2>
      {error && <div className="error-box">{error}</div>}
      {notice && <div className="info-box">{notice}</div>}
      <div className="row">
        <div>
          <div className="panel">
            <h3>{form.id === null ? 'New test case' : `Editing: ${form.name}`}</h3>
            <div className="row">
              <div>
                <label>Name</label>
                <input type="text" value={form.name} onChange={(e) => set({ name: e.target.value })} />
              </div>
              <div>
                <label>Category</label>
                <input
                  type="text"
                  value={form.category}
                  onChange={(e) => set({ category: e.target.value })}
                />
              </div>
            </div>
            <label>User prompt</label>
            <textarea
              rows={3}
              value={form.user_prompt}
              onChange={(e) => set({ user_prompt: e.target.value })}
            />
            <label>System prompt (optional)</label>
            <textarea
              rows={2}
              value={form.system_prompt ?? ''}
              onChange={(e) => set({ system_prompt: e.target.value || null })}
            />
            <label>Expected answer (optional — enables exact match)</label>
            <textarea
              rows={2}
              value={form.expected_answer ?? ''}
              onChange={(e) => set({ expected_answer: e.target.value || null })}
            />
            <div className="row">
              <div>
                <label>Required phrases (comma-separated)</label>
                <input
                  type="text"
                  value={form.required_phrases.join(', ')}
                  onChange={(e) => set({ required_phrases: csv(e.target.value) })}
                />
              </div>
              <div>
                <label>Forbidden phrases (comma-separated)</label>
                <input
                  type="text"
                  value={form.forbidden_phrases.join(', ')}
                  onChange={(e) => set({ forbidden_phrases: csv(e.target.value) })}
                />
              </div>
            </div>
            <label>JSON schema (optional — enables JSON validity + schema checks)</label>
            <textarea rows={3} value={schemaText} onChange={(e) => setSchemaText(e.target.value)} />
            <label>Custom rubric (optional — passed to the LLM judge)</label>
            <textarea
              rows={2}
              value={form.rubric ?? ''}
              onChange={(e) => set({ rubric: e.target.value || null })}
            />
            <div className="row">
              <div>
                <label>Min response chars (blank = ignore)</label>
                <input
                  type="number"
                  value={form.min_response_chars ?? ''}
                  onChange={(e) =>
                    set({ min_response_chars: e.target.value === '' ? null : Number(e.target.value) })
                  }
                />
              </div>
              <div>
                <label>Max response chars (blank = ignore)</label>
                <input
                  type="number"
                  value={form.max_response_chars ?? ''}
                  onChange={(e) =>
                    set({ max_response_chars: e.target.value === '' ? null : Number(e.target.value) })
                  }
                />
              </div>
            </div>
            <div style={{ marginTop: 14, display: 'flex', gap: 8 }}>
              <button className="primary" onClick={save}>
                {form.id === null ? 'Create' : 'Save changes'}
              </button>
              {form.id !== null && (
                <button onClick={() => { setForm(EMPTY); setSchemaText('') }}>Cancel edit</button>
              )}
            </div>
          </div>
        </div>
        <div>
          <div className="panel">
            <h3>Saved cases ({cases.length})</h3>
            {cases.length === 0 && <div className="muted">None yet.</div>}
            {cases.map((tc) => (
              <div key={tc.id} className="model-check">
                <input
                  type="checkbox"
                  checked={selectedCases.includes(tc.id!)}
                  onChange={() =>
                    setSelectedCases((s) =>
                      s.includes(tc.id!) ? s.filter((i) => i !== tc.id) : [...s, tc.id!],
                    )
                  }
                />
                <span style={{ flex: 1 }}>
                  {tc.name} <span className="muted small">— {tc.category}</span>
                </span>
                <button onClick={() => edit(tc)}>Edit</button>
                <button className="danger" onClick={() => remove(tc)}>
                  Del
                </button>
              </div>
            ))}
          </div>
          <div className="panel">
            <h3>Run selected ({selectedCases.length} cases)</h3>
            <label>Models</label>
            <ModelSelector models={models} selected={selectedModels} onChange={setSelectedModels} />
            <label>LLM judge (optional)</label>
            <select value={judgeModel} onChange={(e) => setJudgeModel(e.target.value)}>
              <option value="">No judge</option>
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label}
                </option>
              ))}
            </select>
            <div style={{ marginTop: 14 }}>
              <button className="primary" onClick={runSelected} style={{ width: '100%' }}>
                Run evaluation
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
