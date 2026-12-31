// The one page of the app. Each part is its own component.
import { useState } from 'react'

import Metrics from './components/Metrics/Metrics.jsx'
import Playground from './components/Playground/Playground.jsx'
import RegionStatus from './components/RegionStatus/RegionStatus.jsx'

export default function App() {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState(null) // the last answer from the backend
  const [answered, setAnswered] = useState(0)

  function handleAnswer(answer) {
    setResult(answer)
    setAnswered((count) => count + 1)
  }

  function handlePick(picked) {
    setQuestion(picked)
    // On a phone the question box may be off the screen. This scrolls back to it.
    document.getElementById('question').focus()
  }

  return (
    // The colour of the whole page shows the result, see index.css.
    <main data-status={result?.cache_status}>
      <header>
        <h1>Reasonex</h1>
        <p>Ask a question. If someone asked the same thing before, you get the saved answer.</p>
      </header>

      <Playground
        question={question}
        onQuestion={setQuestion}
        result={result}
        onAsk={() => setResult(null)}
        onAnswer={handleAnswer}
      />

      <Metrics answered={answered} onPick={handlePick} />
      <RegionStatus region={result?.region} />
    </main>
  )
}
