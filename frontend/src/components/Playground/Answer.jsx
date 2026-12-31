// Shows one answer, and where it came from.
import showDollars from '../shared/showDollars.js'

// What each cache status means, in simple words.
const STATUSES = {
  exact_hit: ['Hit', 'The same question was saved, so we did not call the AI.'],
  semantic_hit: ['Hit', 'A question with the same meaning was saved.'],
  miss: ['Miss', 'Nothing was saved, so the AI wrote this answer.'],
  bypass: ['Not cached', 'This question skipped the cache, so the AI wrote this answer.'],
}

// The AI marks bold text like **this**. Stars in code, such as 2**3, are not bold:
// real bold has no space just inside the stars, and no letter or number just outside.
const BOLD = /(?<![\w*])\*\*(?=\S)(.+?)(?<=\S)\*\*(?![\w*])/

// Splitting this way makes every second piece the bold one.
function showBold(text) {
  return text
    .split(BOLD)
    .map((piece, index) => (index % 2 ? <strong key={index}>{piece}</strong> : piece))
}

export default function Answer({ result }) {
  const [name, meaning] = STATUSES[result.cache_status]
  const time = result.response_time_ms

  return (
    <article>
      <div className="outcome">
        <h2>{name}</h2>
        <p className="time">{time < 1 ? '<1' : Math.round(time).toLocaleString()} ms</p>
      </div>
      <p className="meaning">
        {meaning}
        {/* Only a semantic hit has a similarity score. */}
        {result.similarity_score !== null && ` Similarity: ${result.similarity_score.toFixed(2)}.`}
        {` Estimated saving: ${showDollars(result.net_cost_saved)}.`}
      </p>
      <p className="answer">{showBold(result.answer)}</p>
    </article>
  )
}
