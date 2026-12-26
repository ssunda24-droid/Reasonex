// The one page of the app. Each part is its own component.
import Playground from './components/Playground/Playground.jsx'

export default function App() {
  return (
    <main>
      <header>
        <h1>Reasonex</h1>
        <p>Ask a question. If someone asked the same thing before, you get the saved answer.</p>
      </header>

      <Playground />

      {/* Member 2: add <Metrics /> here. */}
      {/* Member 3: add <RegionStatus /> here. */}
    </main>
  )
}
