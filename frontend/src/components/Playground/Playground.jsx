// The question box and the answer.
import { useState } from 'react'

import { askQuestion } from '../../services/api.js'
import Answer from './Answer.jsx'

// One that matches "What is RAG?" by its meaning, and one that skips the cache.
const EXAMPLES = ['Can you explain RAG?', 'What is the weather today?']

export default function Playground({ question, onQuestion, result, onAsk, onAnswer }) {
  const [error, setError] = useState('') // the message to show if it failed
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault() // stop the browser from reloading the page
    setLoading(true)
    onAsk()
    setError('')
    try {
      onAnswer(await askQuestion(question))
    } catch (problem) {
      setError(problem.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section>
      <form onSubmit={handleSubmit}>
        <label htmlFor="question">Your question</label>
        <textarea
          id="question"
          rows="1"
          placeholder="Ask anything"
          value={question}
          onChange={(event) => onQuestion(event.target.value)}
        />
        {/* Not clickable while empty or waiting, so we never pay twice. */}
        <button type="submit" disabled={loading || !question.trim()}>
          {loading ? 'Asking…' : 'Ask'}
        </button>
        <div className="examples">
          {EXAMPLES.map((example) => (
            <button key={example} type="button" onClick={() => onQuestion(example)}>
              {example}
            </button>
          ))}
        </div>
      </form>

      {/* Screen readers read this area aloud when it changes. */}
      <div aria-live="polite">
        {loading && <p className="notice">Looking for a saved answer…</p>}
        {error && <p className="notice error">{error}</p>}
        {result && <Answer result={result} />}
      </div>
    </section>
  )
}
