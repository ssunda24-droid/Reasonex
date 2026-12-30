
// The one page of the app. Each part is its own component.
import { useState } from 'react'

import Metrics from './components/Metrics/Metrics.jsx'
import Playground from './components/Playground/Playground.jsx'
import RegionStatus from './components/RegionStatus/RegionStatus.jsx'

export default function App() {
  const [answered, setAnswered] = useState(0)
  const [region, setRegion] = useState(null)

  function handleAnswer(result) {
    setAnswered((count) => count + 1)
    setRegion(result.region)
  }

  return (
    <main>
      <header>
        <h1>Reasonex</h1>
        <p>Ask a question. If someone asked the same thing before, you get the saved answer.</p>
      </header>

      <Playground onAnswer={handleAnswer} />

      <Metrics answered={answered} />
      <RegionStatus region={region} />
    </main>
  )
}
