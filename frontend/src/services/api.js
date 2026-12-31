// The only file that talks to the backend. Every component uses it.

const API_URL = import.meta.env.VITE_API_URL
// Optional: a second region to ask when the first one fails.
const BACKUP_API_URL = import.meta.env.VITE_BACKUP_API_URL

// The backend can wait up to 60 seconds for the AI, so wait a little longer.
const TIMEOUT_MS = 70_000

function send(url, options) {
  return fetch(url, { ...options, signal: AbortSignal.timeout(TIMEOUT_MS) })
}

// DNS takes minutes to move to the other region, so try it ourselves straight away.
async function sendWithBackup(path, options) {
  try {
    const response = await send(API_URL + path, options)
    if (response.status !== 503 || !BACKUP_API_URL) return response
  } catch (error) {
    // After a timeout the first region may still be answering. Asking again could
    // pay for the AI twice.
    if (error.name === 'TimeoutError' || !BACKUP_API_URL) throw error
  }
  return send(BACKUP_API_URL + path, options)
}

// Send a request and return the data. If it fails, throw an Error that has a
// message we can show to the user.
async function callApi(path, options = {}) {
  if (!API_URL) {
    throw new Error('The backend address is missing. Set VITE_API_URL and start again.')
  }

  let response
  try {
    response = await sendWithBackup(path, options)
  } catch (error) {
    // No reply at all: it took too long, or the backend is not running.
    throw new Error(
      error.name === 'TimeoutError'
        ? 'This took too long. Please try again.'
        : 'We could not reach the server. Please try again soon.',
      { cause: error },
    )
  }

  // The body may not be JSON, for example if the load balancer sent the error.
  const body = await response.json().catch(() => null)
  if (!response.ok || body === null) {
    // The backend already writes a clear message for each kind of error.
    throw new Error(body?.error?.message ?? 'Something went wrong. Please try again.')
  }
  return body
}

export function askQuestion(question) {
  return callApi('/v1/chat/completions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
}

export function getMetrics() {
  return callApi('/v1/metrics')
}
