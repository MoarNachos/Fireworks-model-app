/** Plain-English explanations for metrics and terms, shown in popovers.
 *  Tone rule: explain what it is and why it matters; never promise outcomes. */

export interface Explanation {
  term: string
  plainEnglish: string
  whyItMatters: string
}

export const EXPLANATIONS: Record<string, Explanation> = {
  latency: {
    term: 'Response time',
    plainEnglish: 'How long the model took to produce its whole answer, measured by this app.',
    whyItMatters: 'Interactive apps feel broken past a few seconds; batch jobs may not care at all.',
  },
  ttft: {
    term: 'Time to first token',
    plainEnglish: 'How quickly the answer started arriving, when Fireworks reports it.',
    whyItMatters: 'In a chat UI, a fast start feels alive even if the full answer takes longer.',
  },
  tokens: {
    term: 'Tokens',
    plainEnglish: 'The chunks of text models read and write — roughly ¾ of a word each.',
    whyItMatters: 'Billing and context limits are in tokens, not words. Output tokens usually cost more.',
  },
  cost: {
    term: 'Estimated cost',
    plainEnglish: 'Token usage × the per-model price configured in models.json.',
    whyItMatters: 'One answer is cents or less; a million answers is a budget line. Shown only when pricing is configured.',
  },
  finish_reason: {
    term: 'Finish reason',
    plainEnglish: '"stop" means the model finished naturally; "length" means it hit the max-token ceiling mid-thought.',
    whyItMatters: 'A "length" finish often looks like a worse answer — it may just need more headroom.',
  },
  det_scores: {
    term: 'Deterministic checks',
    plainEnglish: 'Objective pass/fail-style checks (exact match, valid JSON, required phrases, length bounds) run by this app, not a model.',
    whyItMatters: "They don't measure eloquence — they measure whether hard requirements were met.",
  },
  judge_scores: {
    term: 'Judge scores',
    plainEnglish: 'A separate Fireworks model graded the answers anonymously (A/B/C, temperature 0) on six quality dimensions.',
    whyItMatters: 'Useful signal for open-ended prompts where no exact answer exists — but it is one model\'s opinion.',
  },
  context_window: {
    term: 'Context window',
    plainEnglish: 'The maximum text (in tokens) a model can consider at once — your prompt plus its answer.',
    whyItMatters: 'Long documents and large codebases simply don\'t fit in small windows.',
  },
  temperature: {
    term: 'Temperature',
    plainEnglish: 'How much the model varies its word choices. Lower is steadier; higher is more surprising.',
    whyItMatters: 'Extraction and support usually want low; brainstorming and creative writing may want high.',
  },
  top_p: {
    term: 'Top-p',
    plainEnglish: 'Limits word choices to the most likely ones adding up to probability p. Lower means a narrower, safer vocabulary per step.',
    whyItMatters: 'An alternative to temperature for controlling variety — most apps tune one, not both.',
  },
  max_tokens: {
    term: 'Max output tokens',
    plainEnglish: 'The ceiling on how much the model may write. It is a limit, not a target.',
    whyItMatters: 'Too low and answers get cut off ("length"); reasoning models also spend tokens on hidden thinking.',
  },
  reasoning: {
    term: 'Reasoning models',
    plainEnglish: 'Models that think step by step (in a hidden scratchpad) before answering.',
    whyItMatters: 'Often more accurate on hard problems, but slower and pricier — the thinking costs tokens too.',
  },
}
