/** Subtle "Powered by Fireworks Serverless" indicator — native, not promotional. */
export default function FireworksBadge() {
  return (
    <a
      className="fireworks-badge"
      href="https://fireworks.ai"
      target="_blank"
      rel="noreferrer"
      title="All comparisons run on Fireworks Serverless inference"
    >
      <span className="fireworks-badge-dot" aria-hidden="true" />
      Powered by Fireworks Serverless
    </a>
  )
}
