// Shows both regions, and which one answered the last question.
const REGIONS = {
  'us-east-1': { name: 'Virginia', role: 'primary' },
  'us-west-2': { name: 'Oregon', role: 'backup' },
}

export default function RegionStatus({ region }) {
  return (
    <section className="regions" aria-label="Regions" aria-live="polite">
      {Object.entries(REGIONS).map(([id, { name, role }]) => (
        <p key={id} className={id === region ? 'answered' : undefined}>
          {name} ({id}), {id === region ? 'answered' : role}
        </p>
      ))}
    </section>
  )
}
