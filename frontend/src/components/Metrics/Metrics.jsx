// Totals for all questions, from every app copy and both regions.
import { useEffect, useState } from 'react'

import { getMetrics } from '../../services/api.js'
import showDollars from '../shared/showDollars.js'

// The backend saves a question's numbers just after it replies, so wait a moment.
const SAVE_DELAY_MS = 1_000

// "answered" goes up by one after each answer, which loads the totals again.
export default function Metrics({ answered }) {
  const [totals, setTotals] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let outdated = false // true once a newer refresh has started

    async function load() {
      try {
        const latest = await getMetrics()
        if (outdated) return
        setTotals(latest)
        setError('')
      } catch (problem) {
        if (!outdated) setError(problem.message)
      }
    }

    const timer = setTimeout(load, answered ? SAVE_DELAY_MS : 0)
    return () => {
      outdated = true
      clearTimeout(timer)
    }
  }, [answered])

  return (
    <section className="metrics" aria-labelledby="metrics-title">
      <h2 id="metrics-title">All questions so far</h2>
      {error && <p className="error">Totals are not available. {error}</p>}
      {!error && !totals && <p>Loading totals…</p>}
      {!error && totals && <Totals totals={totals} />}
    </section>
  )
}

function Totals({ totals }) {
  const hits = totals.exact_hits + totals.semantic_hits
  // Questions that skipped the cache could never be a hit, so leave them out.
  const lookups = hits + totals.misses
  const hitRate = lookups ? Math.round((hits / lookups) * 100) : 0

  const items = [
    ['Questions', totals.total_requests.toLocaleString()],
    ['Hits', hits.toLocaleString()],
    ['Misses', totals.misses.toLocaleString()],
    ['Not cached', totals.bypasses.toLocaleString()],
    ['Hit rate', `${hitRate}%`],
    ['Average time', `${Math.round(totals.average_response_time_ms).toLocaleString()} ms`],
    ['Saved (estimate)', showDollars(totals.net_cost_saved)],
  ]

  return (
    <dl>
      {items.map(([name, value]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  )
}
