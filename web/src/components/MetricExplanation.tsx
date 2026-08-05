import { EXPLANATIONS } from '../lib/explanations'

/**
 * Inline "what does this mean?" affordance. Renders the metric label with a
 * ? chip; hovering/focusing reveals a plain-English explanation.
 */
export default function MetricExplanation({ termKey }: { termKey: string }) {
  const ex = EXPLANATIONS[termKey]
  if (!ex) return null
  return (
    <span className="metric-explainer" tabIndex={0} aria-label={`${ex.term}: ${ex.plainEnglish}`}>
      <span className="metric-explainer-icon" aria-hidden="true">?</span>
      <span className="metric-popover" role="tooltip">
        <b>{ex.term}</b>
        <span>{ex.plainEnglish}</span>
        <span className="muted">{ex.whyItMatters}</span>
      </span>
    </span>
  )
}
