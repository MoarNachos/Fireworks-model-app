// TypeScript mirrors of the API schemas in server/schemas_api.py.

export interface ModelSpec {
  id: string
  label: string
  provider: string
  family: string
  description: string
  context_window: number | null
  capabilities: string[]
  strengths: string[]
  tradeoffs: string[]
  input_usd_per_mtok: number | null
  output_usd_per_mtok: number | null
  pricing_verified: boolean
}

export type RunState = 'pending' | 'running' | 'completed' | 'failed'

export interface ArchetypeWeights {
  quality: number
  speed: number
  cost: number
  consistency: number
}

export interface Archetype {
  id: string
  name: string
  icon: string
  tagline: string
  description: string
  what_matters: string[]
  suggested_capabilities: string[]
  weights: ArchetypeWeights
}

export interface RunStatus {
  id: number
  status: RunState
  kind: string
  created_at: string
  completed_at: string | null
  model_ids: string[]
  prompt: string
  system_prompt: string | null
  archetype_id: string | null
  label: string | null
  parent_run_id: number | null
  config: Record<string, unknown>
  winner_model_id: string | null
  responses_completed: number
  responses_total: number
  error: string | null
}

export interface ModelResponse {
  id: number | null
  run_id: number | null
  test_case_id: number | null
  model_id: string
  content: string | null
  reasoning_content: string | null
  error: string | null
  latency_s: number | null
  ttft_s: number | null
  prompt_tokens: number | null
  completion_tokens: number | null
  total_tokens: number | null
  finish_reason: string | null
  retry_count: number
  fireworks_headers: Record<string, string>
  estimated_cost_usd: number | null
  created_at: string
}

export interface AutomaticScore {
  id: number | null
  response_id: number
  evaluator: string
  score: number
  passed: boolean
  details: string
  created_at: string
}

export interface HumanRating {
  id: number | null
  response_id: number
  run_id: number
  kind: 'thumbs_up' | 'thumbs_down' | 'winner' | 'note'
  notes: string
  created_at: string
}

export interface ResponseDetail {
  response: ModelResponse
  scores: AutomaticScore[]
  ratings: HumanRating[]
}

export interface RunDetail {
  run: RunStatus
  responses: ResponseDetail[]
  badges: Record<string, string[]>
}

export interface CreateRunRequest {
  kind: 'compare' | 'evalset'
  prompt?: string
  system_prompt?: string | null
  model_ids: string[]
  temperature?: number
  top_p?: number | null
  max_tokens?: number
  timeout_s?: number
  concurrency?: number
  test_case_ids?: number[]
  judge_model_id?: string | null
  archetype_id?: string | null
  label?: string | null
  parent_run_id?: number | null
}

export interface TestCase {
  id: number | null
  name: string
  category: string
  user_prompt: string
  system_prompt: string | null
  expected_answer: string | null
  required_phrases: string[]
  forbidden_phrases: string[]
  json_schema: Record<string, unknown> | null
  rubric: string | null
  min_response_chars: number | null
  max_response_chars: number | null
}

export interface ModelAggregate {
  model_id: string
  responses: number
  error_rate: number | null
  mean_latency_s: number | null
  median_latency_s: number | null
  mean_ttft_s: number | null
  avg_prompt_tok: number | null
  avg_completion_tok: number | null
  total_cost_usd: number | null
  det_score_0_10: number | null
  judge_score_0_10: number | null
  human_win_rate: number | null
}

export interface AggregateResults {
  models: ModelAggregate[]
  total_runs: number
  total_responses: number
}

export interface TrendPoint {
  date: string
  model_id: string
  value: number
}

export interface ModelFit {
  model_id: string
  label: string
  fit_score: number
  reasons: string[]
  caveats: string[]
  prefer_when: string | null
}

export interface RecommendationResult {
  archetype_id: string | null
  archetype_name: string | null
  best_fit: ModelFit | null
  alternatives: ModelFit[]
  tradeoffs: string[]
  testing_checklist: string[]
  human_winner_model_id: string | null
  insufficient_data: boolean
  disclaimer: string
}

export interface Recipe {
  id: string
  name: string
  icon: string
  archetype_id: string
  description: string
  example_prompt: string
  system_instruction: string
  recommended_params: Record<string, number>
  qualities_evaluated: string[]
  suggested_model_categories: string[]
  why_useful: string
  test_case: {
    name: string
    category: string
  }
}
