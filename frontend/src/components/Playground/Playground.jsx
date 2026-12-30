// The question box and the answer.
import { useState } from 'react'

import { askQuestion } from '../../services/api.js'
import Answer from './Answer.jsx'

const EXAMPLES = ['What is RAG?', 'Can you explain RAG?', 'What is the weather today?']

export default function Playground({ onAnswer }) {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState(null) // the last answer from the backend
  const [error, setError] = useState('') // the message to show if it failed
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault() // stop the browser from reloading the page
    setLoading(true)
    setResult(null)
    setError('')
    try {
      const response = await askQuestion(question)
      setResult(response)
      onAnswer(response)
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
          rows="3"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <div className="row">
          {/* Not clickable while empty or waiting, so we never pay twice. */}
          <button type="submit" disabled={loading || !question.trim()}>
            {loading ? 'Asking…' : 'Ask'}
          </button>
          {EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              className="example"
              onClick={() => setQuestion(example)}
            >
              {example}
            </button>
          ))}
        </div>
      </form>

      {/* Screen readers read this area aloud when it changes. */}
      <div aria-live="polite">
        {loading && <p>Looking for a saved answer…</p>}
        {error && <p className="error">{error}</p>}
        {result && <Answer result={result} />}
      </div>
    </section>
  )
}
