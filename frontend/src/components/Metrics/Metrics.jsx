// The most asked questions, and totals from every app copy and both regions.
import { useEffect, useState } from 'react'

import { getMetrics } from '../../services/api.js'
import showDollars from '../shared/showDollars.js'

// The backend saves a question's numbers just after it replies, so wait a moment.
const SAVE_DELAY_MS = 1_000

// Shown when nothing is popular yet, or the totals are not available.
const FIRST_QUESTIONS = ['What is RAG?', 'What is a load balancer?', 'What is Docker?']

// "answered" goes up by one after each answer, which loads the totals again.
export default function Metrics({ answered, onPick }) {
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

  const popular = totals?.popular_questions ?? []

  return (
    <section className="metrics" aria-labelledby="questions-title">
      <h2 id="questions-title">{popular.length ? 'Most asked' : 'Try one of these'}</h2>
      <ul>
        {popular.map(({ question, times_asked: times }) => (
          <li key={question}>
            <button type="button" onClick={() => onPick(question)}>
              {question}
            </button>
            <span>{times === 1 ? 'once' : `${times.toLocaleString()} times`}</span>
          </li>
        ))}
        {!popular.length &&
          FIRST_QUESTIONS.map((question) => (
            <li key={question}>
              <button type="button" onClick={() => onPick(question)}>
                {question}
              </button>
            </li>
          ))}
      </ul>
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
  const count = (number) => number.toLocaleString()

  return (
    <p>
      All questions so far: {count(totals.total_requests)}. Hits: {count(hits)}. Misses:{' '}
      {count(totals.misses)}. Not cached: {count(totals.bypasses)}. Hit rate: {hitRate}%. Average
      time: {count(Math.round(totals.average_response_time_ms))} ms. Estimated saving:{' '}
      {showDollars(totals.net_cost_saved)}.
    </p>
  )
}
