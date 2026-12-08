import assert from 'node:assert/strict'
import {createRequire} from 'node:module'

const {chromium} = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const base = process.env.UI_BASE_URL || 'http://127.0.0.1:5174'
const browser = await chromium.launch({channel:'msedge', headless:true})

try {
  for (const [width, height] of [[320,568], [390,844], [1024,768], [1440,900]]) {
    const page = await browser.newPage({viewport:{width,height}, reducedMotion:'reduce'})
    await page.goto(base + '/explore')
    const photo = page.locator('.intro .editorial-photo')
    const credit = photo.locator('summary')
    const links = photo.locator('.credit-details a')
    await photo.locator('img').evaluate(image => image.decode())
    await photo.evaluate(el => el.scrollIntoView({block:'center', behavior:'instant'}))
    // Scrolling the control itself can move a clipped figure internally and mask the defect.
    const canPointTo = element => {
      const box = element.getBoundingClientRect()
      return element.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2))
    }
    assert.ok(await credit.evaluate(canPointTo), 'visible credit control at ' + width)
    await credit.click()
    assert.equal(await links.count(), 2)
    for (const link of await links.all()) {
      assert.ok(await link.evaluate(canPointTo), 'visible credit link at ' + width)
      assert.match(await link.getAttribute('href'), /^https:\/\//)
    }
    await credit.focus()
    await page.keyboard.press('Enter')
    assert.equal(await photo.locator('details').getAttribute('open'), null)
    await page.close()
  }
  console.log('PASS Explore banner photography credits at 320, 390, 1024 and 1440px')
} finally { await browser.close() }
