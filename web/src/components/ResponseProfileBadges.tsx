import { badgeMeta } from '../lib/badges'

/** Comparative "response profile" chips — derived from this run's real data. */
export default function ResponseProfileBadges({ badges }: { badges: string[] }) {
  if (badges.length === 0) return null
  return (
    <div className="badge-row">
      {badges.map((key) => {
        const meta = badgeMeta(key)
        return (
          <span key={key} className="profile-badge" title={meta.explanation}>
            <span aria-hidden="true">{meta.icon}</span> {meta.label}
          </span>
        )
      })}
    </div>
  )
}
