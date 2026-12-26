// Shows one answer, and where it came from.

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

// Savings are tiny, so show many digits. A minus means we paid more than we saved.
function showDollars(amount) {
  return `${amount < 0 ? '-' : ''}$${Math.abs(amount).toFixed(7)}`
}

export default function Answer({ result }) {
  const [name, meaning] = STATUSES[result.cache_status]

  return (
    <article>
      <h2 className={result.cache_status}>{name}</h2>
      <p>{meaning}</p>

      <dl>
        <div>
          <dt>Response time</dt>
          <dd>{Math.round(result.response_time_ms).toLocaleString()} ms</dd>
        </div>
        {/* Only a semantic hit has a similarity score. */}
        {result.similarity_score !== null && (
          <div>
            <dt>Similarity</dt>
            <dd>{result.similarity_score.toFixed(2)}</dd>
          </div>
        )}
        <div>
          <dt>Saved (estimate)</dt>
          <dd>{showDollars(result.net_cost_saved)}</dd>
        </div>
        <div>
          <dt>Region</dt>
          <dd>{result.region}</dd>
        </div>
      </dl>

      <p className="answer">{showBold(result.answer)}</p>
    </article>
  )
}
