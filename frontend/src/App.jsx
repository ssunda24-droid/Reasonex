// The one page of the app. Each part is its own component.
import { useState } from 'react'

import Metrics from './components/Metrics/Metrics.jsx'
import Playground from './components/Playground/Playground.jsx'

export default function App() {
  const [answered, setAnswered] = useState(0) // answers we got on this visit

  return (
    <main>
      <header>
        <h1>Reasonex</h1>
        <p>Ask a question. If someone asked the same thing before, you get the saved answer.</p>
      </header>

      <Playground onAnswer={() => setAnswered((count) => count + 1)} />

      <Metrics answered={answered} />
      {/* Member 3: add <RegionStatus /> here. */}
    </main>
  )
}
