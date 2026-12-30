
// Shows which region answered the last question.
const REGIONS = {
  'us-east-1': { name: 'Virginia', role: 'Primary' },
  'us-west-2': { name: 'Oregon', role: 'Secondary' },
}

export default function RegionStatus({ region }) {
  const details = REGIONS[region]

  return (
    <section className="region-status" aria-live="polite">
      <h2>Region status</h2>

      {region ? (
        <dl>
          <div>
            <dt>Last serving region</dt>
            <dd>{details ? `${details.name} (${region})` : region}</dd>
          </div>
          <div>
            <dt>Region role</dt>
            <dd>{details?.role ?? 'Unknown'}</dd>
          </div>
        </dl>
      ) : (
        <p>Ask a question to see which region answers.</p>
      )}
    </section>
  )
}
