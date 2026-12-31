// Checks when the page asks the backup region. Run it with: npm test
import assert from 'node:assert/strict'
import { after, before, beforeEach, test } from 'node:test'
import { createServer } from 'vite'

process.env.VITE_API_URL = 'https://main.test'
process.env.VITE_BACKUP_API_URL = 'https://backup.test'

const saved = () => Response.json({ answer: 'saved' })
const failed = (status) => () => Response.json({ error: { message: `error ${status}` } }, { status })

let vite, api, calls, mainReply, backupReply

before(async () => {
  // Vite fills in import.meta.env, which plain Node does not have.
  vite = await createServer({ server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' })
  api = await vite.ssrLoadModule('/src/services/api.js')
  globalThis.fetch = async (url, options) => {
    calls.push([new URL(url).host, options.body])
    return url.startsWith('https://main.test') ? mainReply() : backupReply()
  }
})
after(() => vite.close())
beforeEach(() => {
  calls = []
  mainReply = backupReply = saved
})

const hosts = () => calls.map(([host]) => host)

test('uses only the main region while it works', async () => {
  await api.askQuestion('Hi')
  assert.deepEqual(hosts(), ['main.test'])
})

test('sends the same question to the backup after a 503', async () => {
  mainReply = failed(503)
  assert.deepEqual(await api.askQuestion('Hi'), { answer: 'saved' })
  assert.deepEqual(hosts(), ['main.test', 'backup.test'])
  assert.equal(calls[1][1], calls[0][1])
})

test('uses the backup when the main region cannot be reached', async () => {
  mainReply = () => { throw new TypeError('Failed to fetch') }
  assert.deepEqual(await api.getMetrics(), { answer: 'saved' })
})

test('does not ask again after a timeout, because that could pay for the AI twice', async () => {
  mainReply = () => { throw new DOMException('slow', 'TimeoutError') }
  await assert.rejects(api.askQuestion('Hi'), /took too long/)
  assert.deepEqual(hosts(), ['main.test'])
})

test('does not ask again after other errors, such as too many questions', async () => {
  mainReply = failed(429)
  await assert.rejects(api.askQuestion('Hi'), /error 429/)
  assert.deepEqual(hosts(), ['main.test'])
})

test('shows an error when both regions fail', async () => {
  mainReply = backupReply = failed(503)
  await assert.rejects(api.askQuestion('Hi'), /error 503/)
  assert.deepEqual(hosts(), ['main.test', 'backup.test'])
})
