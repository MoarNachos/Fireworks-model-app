import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import type { RunDetail } from '../types'

/**
 * Polls GET /api/runs/:id/detail while the run is active.
 *
 * When `watchJudge` is true (after the user triggers judging), polling
 * continues until judge scores appear in the detail payload or a generous
 * timeout passes — replacing the old fixed 45-second guess.
 */
export function useRunDetail(runId: number | null, intervalMs = 2000) {
  const [detail, setDetail] = useState<RunDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [watchJudge, setWatchJudge] = useState(false)
  const judgeDeadline = useRef<number>(0)

  const startJudgeWatch = () => {
    judgeDeadline.current = Date.now() + 120_000
    setWatchJudge(true)
  }

  useEffect(() => {
    if (runId === null) return
    let timer: ReturnType<typeof setTimeout>
    let cancelled = false

    const hasJudgeScores = (d: RunDetail) =>
      d.responses.some((r) => r.scores.some((s) => s.evaluator.startsWith('judge.')))

    const poll = async () => {
      try {
        const d = await api.runDetail(runId)
        if (cancelled) return
        setDetail(d)
        const active = d.run.status === 'pending' || d.run.status === 'running'
        let judging = false
        if (watchJudge) {
          if (hasJudgeScores(d) || Date.now() > judgeDeadline.current) {
            setWatchJudge(false)
          } else {
            judging = true
          }
        }
        if (active || judging) timer = setTimeout(poll, intervalMs)
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e))
      }
    }
    poll()
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [runId, intervalMs, watchJudge])

  const refresh = async () => {
    if (runId === null) return
    setDetail(await api.runDetail(runId))
  }

  return { detail, error, refresh, startJudgeWatch, watchingJudge: watchJudge }
}
