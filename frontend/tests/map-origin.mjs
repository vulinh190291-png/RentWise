import assert from 'node:assert/strict'

const base = new URL(process.env.UI_BASE_URL || 'http://127.0.0.1:5174')
assert.ok(base.protocol === 'http:' && ['127.0.0.1', 'localhost'].includes(base.hostname) &&
  !base.username && !base.password && base.pathname === '/' && !base.search && !base.hash,
  'UI_BASE_URL must be a local HTTP origin')
export const origin = base.origin
console.log('Map test origin', origin)

export async function visit(page, path = '/explore') {
  const response = await page.goto(origin + path)
  const actual = new URL(page.url())
  assert.ok(response?.ok() && actual.origin === origin && actual.pathname === path,
    'Unexpected map test destination or status')
}
