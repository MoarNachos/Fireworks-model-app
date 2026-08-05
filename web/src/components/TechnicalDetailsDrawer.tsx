import type { ModelResponse } from '../types'

interface Props {
  response: ModelResponse
  runConfig: Record<string, unknown>
}

/**
 * The engineering under the hood: exact Fireworks model ID, request
 * settings, API path, raw headers, and how scores were produced. Keeps the
 * main interface approachable while the depth stays one click away.
 */
export default function TechnicalDetailsDrawer({ response: r, runConfig }: Props) {
  return (
    <details className="tech-drawer">
      <summary>Technical details</summary>
      <div className="tech-grid small">
        <div>
          <div className="muted">Fireworks model ID</div>
          <code>{r.model_id}</code>
        </div>
        <div>
          <div className="muted">API</div>
          <code>POST https://api.fireworks.ai/inference/v1/chat/completions</code>
        </div>
        <div>
          <div className="muted">Request settings</div>
          <code>
            temperature={String(runConfig.temperature ?? 'default')}
            {runConfig.top_p != null ? `, top_p=${String(runConfig.top_p)}` : ''}
            , max_tokens={String(runConfig.max_tokens ?? 'default')}
          </code>
        </div>
        <div>
          <div className="muted">Tokens (prompt / completion / total)</div>
          <code>
            {r.prompt_tokens ?? '?'} / {r.completion_tokens ?? '?'} / {r.total_tokens ?? '?'}
          </code>
        </div>
        <div>
          <div className="muted">Performance</div>
          <code>
            total {r.latency_s?.toFixed(3) ?? 'n/a'}s
            {r.ttft_s != null ? ` · ttft ${r.ttft_s.toFixed(3)}s` : ' · ttft not reported'}
            {' '}· retries {r.retry_count}
          </code>
        </div>
        <div>
          <div className="muted">Evaluation</div>
          <code>
            deterministic checks where the scenario defines them; anonymized
            A/B/C LLM judge (temperature 0, validated JSON verdicts) when triggered
          </code>
        </div>
      </div>
      {Object.keys(r.fireworks_headers).length > 0 && (
        <>
          <div className="muted small" style={{ marginTop: 8 }}>Fireworks response headers</div>
          <pre>{JSON.stringify(r.fireworks_headers, null, 2)}</pre>
        </>
      )}
    </details>
  )
}
