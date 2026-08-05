import type {
  AggregateResults,
  Archetype,
  CreateRunRequest,
  ModelSpec,
  Recipe,
  RecommendationResult,
  RunDetail,
  RunStatus,
  TestCase,
  TrendPoint,
} from './types'

const BASE = '/api'

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body)
    } catch { /* keep statusText */ }
    throw new Error(`${res.status}: ${detail}`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export const api = {
  models: () => req<ModelSpec[]>('/models'),
  archetypes: () => req<Archetype[]>('/archetypes'),
  recipes: () => req<Recipe[]>('/recipes'),
  runRecipe: (recipeId: string, modelIds: string[], judgeModelId?: string) =>
    req<RunStatus>(`/recipes/${recipeId}/run`, {
      method: 'POST',
      body: JSON.stringify({ model_ids: modelIds, judge_model_id: judgeModelId ?? null }),
    }),

  createRun: (body: CreateRunRequest) =>
    req<RunStatus>('/runs', { method: 'POST', body: JSON.stringify(body) }),
  listRuns: (limit = 50, offset = 0) =>
    req<RunStatus[]>(`/runs?limit=${limit}&offset=${offset}`),
  runStatus: (id: number) => req<RunStatus>(`/runs/${id}`),
  runDetail: (id: number) => req<RunDetail>(`/runs/${id}/detail`),
  recommendation: (id: number) => req<RecommendationResult>(`/runs/${id}/recommendation`),
  rerun: (runId: number, body: {
    model_id: string
    temperature?: number | null
    top_p?: number | null
    max_tokens?: number | null
    system_prompt?: string | null
  }) => req<RunStatus>(`/runs/${runId}/rerun`, {
    method: 'POST',
    body: JSON.stringify(body),
  }),
  listReruns: (runId: number) => req<RunStatus[]>(`/runs/${runId}/reruns`),

  rate: (responseId: number, kind: string, notes = '') =>
    req<{ ok: boolean }>(`/responses/${responseId}/rating`, {
      method: 'POST',
      body: JSON.stringify({ kind, notes }),
    }),

  judge: (runId: number, judgeModelId: string) =>
    req<{ ok: boolean }>(`/runs/${runId}/judge`, {
      method: 'POST',
      body: JSON.stringify({ judge_model_id: judgeModelId }),
    }),

  aggregate: (filters: Record<string, string>) => {
    const qs = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString()
    return req<AggregateResults>(`/results/aggregate${qs ? '?' + qs : ''}`)
  },
  trends: (metric: string, modelIds?: string[]) =>
    req<TrendPoint[]>(
      `/results/trends?metric=${metric}${modelIds?.length ? '&model_ids=' + modelIds.join(',') : ''}`,
    ),
  categories: () => req<string[]>('/results/categories'),

  listTestCases: () => req<TestCase[]>('/test-cases'),
  createTestCase: (tc: TestCase) =>
    req<TestCase>('/test-cases', { method: 'POST', body: JSON.stringify(tc) }),
  updateTestCase: (tc: TestCase) =>
    req<TestCase>(`/test-cases/${tc.id}`, { method: 'PUT', body: JSON.stringify(tc) }),
  deleteTestCase: (id: number) =>
    req<void>(`/test-cases/${id}`, { method: 'DELETE' }),
}

export function exportUrl(format: 'csv' | 'jsonl', filters: Record<string, string>): string {
  const qs = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString()
  return `${BASE}/results/export/${format}${qs ? '?' + qs : ''}`
}
