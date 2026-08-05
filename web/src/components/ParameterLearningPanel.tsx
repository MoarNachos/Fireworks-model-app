interface Props {
  temperature: number
  onTemperature: (v: number) => void
  topP: number | null
  onTopP: (v: number | null) => void
  maxTokens: number
  onMaxTokens: (v: number) => void
  systemPrompt: string
  onSystemPrompt: (v: string) => void
}

function ParamExplainer({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="param-explainer">
      <div className="param-explainer-title">{title}</div>
      <div className="muted small">{children}</div>
    </div>
  )
}

/**
 * Model parameters, taught in plain English. Copy deliberately avoids
 * promising outcomes — settings shift tendencies, not guarantees.
 */
export default function ParameterLearningPanel({
  temperature, onTemperature,
  topP, onTopP,
  maxTokens, onMaxTokens,
  systemPrompt, onSystemPrompt,
}: Props) {
  return (
    <div className="param-panel">
      <div className="param-control">
        <label htmlFor="p-temp">Temperature — {temperature.toFixed(2)}</label>
        <input
          id="p-temp"
          type="range"
          min={0}
          max={2}
          step={0.05}
          value={temperature}
          onChange={(e) => onTemperature(parseFloat(e.target.value))}
        />
        <ParamExplainer title="How much should answers vary?">
          Lower values usually produce more consistent, predictable answers.
          Higher values allow more variation and creativity. The same setting
          can feel different across models — a "spicy" model at 0.8 may still
          be tamer than a creative one at 0.6.
        </ParamExplainer>
      </div>

      <div className="param-control">
        <label htmlFor="p-topp">
          Top-p — {topP === null ? 'model default' : topP.toFixed(2)}
        </label>
        <div className="param-inline">
          <input
            id="p-topp"
            type="range"
            min={0.05}
            max={1}
            step={0.05}
            value={topP ?? 1}
            disabled={topP === null}
            onChange={(e) => onTopP(parseFloat(e.target.value))}
          />
          <button
            type="button"
            className="small-btn"
            onClick={() => onTopP(topP === null ? 0.9 : null)}
          >
            {topP === null ? 'Enable' : 'Use default'}
          </button>
        </div>
        <ParamExplainer title="Another lens on variety.">
          Top-p limits how far down the list of likely next words the model
          may look. Lower values narrow its choices — often steadier, more
          literal wording. It overlaps with temperature; most apps tune one,
          not both. Off means each model uses its own default.
        </ParamExplainer>
      </div>

      <div className="param-control">
        <label htmlFor="p-maxtok">Max output tokens</label>
        <input
          id="p-maxtok"
          type="number"
          min={1}
          value={maxTokens}
          onChange={(e) => onMaxTokens(Math.max(1, parseInt(e.target.value) || 1))}
        />
        <ParamExplainer title="A ceiling, not a target.">
          The most the model may write before it's cut off (a token is roughly
          ¾ of a word). Too low and answers end mid-sentence — you'll see
          finish reason "length". Reasoning models also spend tokens on
          thinking, so give them generous headroom.
        </ParamExplainer>
      </div>

      <div className="param-control">
        <label htmlFor="p-system">System instructions (optional)</label>
        <textarea
          id="p-system"
          rows={2}
          value={systemPrompt}
          onChange={(e) => onSystemPrompt(e.target.value)}
          placeholder="Set the assistant's role, tone, or output rules…"
        />
        <ParamExplainer title="The standing order behind every reply.">
          System instructions shape every answer — role, tone, format rules.
          Models follow them with different discipline, which is exactly the
          kind of difference this lab helps you see.
        </ParamExplainer>
      </div>
    </div>
  )
}
