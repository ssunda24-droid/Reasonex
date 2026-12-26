// Savings are tiny, so show many digits. A minus means we paid more than we saved.
export default function showDollars(amount) {
  return `${amount < 0 ? '-' : ''}$${Math.abs(amount).toFixed(7)}`
}
