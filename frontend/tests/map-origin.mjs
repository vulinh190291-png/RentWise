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

// The national view contains both land and blue coastal water. "complete" can fire
// while the post-fit tiles still show a blank background with only the markers.
// Inspect a screenshot, never the SDK source or its internal canvas. Keep manual
// review of labels, map detail and native attribution as separate requirements.
export async function waitForOverview(page, canvas, evidencePath) {
  await canvas.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'instant' }))
  const started = Date.now()
  let waterFraction = 0
  do {
    const png = await canvas.screenshot({ timeout: 5000 })
    waterFraction = await page.evaluate(async data => {
      const image = new Image()
      image.src = 'data:image/png;base64,' + data
      await image.decode()
      const context = new OffscreenCanvas(96, 72).getContext('2d')
      context.drawImage(image, 0, 0, 96, 72)
      const pixels = context.getImageData(0, 14, 96, 50).data
      let blue = 0
      for (let i = 0; i < pixels.length; i += 4) {
        const [r, g, b] = pixels.subarray(i, i + 3)
        if (b > 200 && g > 130 && b - r > 26 && b - g > 10) blue++
      }
      return blue / (pixels.length / 4)
    }, png.toString('base64'))
    if (waterFraction > 0.015 && waterFraction < 0.9) return { waterFraction, waitMs: Date.now() - started }
    await page.waitForTimeout(600)
  } while (Date.now() - started < 15000)
  if (evidencePath) await canvas.screenshot({ path: evidencePath })
  throw new Error('National basemap not confirmed by screenshot. Coastal water fraction: ' + waterFraction)
}
