import assert from 'node:assert/strict'
import { mkdir, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'

const bases = (process.env.COMPARE_API_BASES || 'http://127.0.0.1:8084,http://127.0.0.1:8085').split(',')
const site = process.env.UI_BASE_URL || 'http://127.0.0.1:5182'
const out = process.env.UI_SCREENSHOT_DIR
if (out) await mkdir(out, { recursive: true })

const samples = {
  beijing: [50667, 89090, 'https://tjj.beijing.gov.cn/tjsj_31433/tjgb_31445/ndgb_31446/202603/t20260326_4566469.html'],
  shanghai: [54765, 91987, 'https://tjj.sh.gov.cn/tjgb/20260330/e0772941e8e041eaaad2df850b44ef98.html'],
  suzhou: [50196, 80796, 'https://tjj.suzhou.gov.cn/sztjj/tjgb/202604/3dc4b574cabd4e86b36ec5d3280e927c.shtml'],
}
const indicators = [['cost', '全体居民人均消费支出'], ['employment', '全体居民人均可支配收入']]
const reports = []
for (const host of bases) {
  const api = host.trim() + '/api/content'
  const get = async path => {
    const res = await fetch(api + path)
    assert.equal(res.status, 200, path)
    return res.json()
  }
  const cities = await get('/cities')
  assert.equal(cities.length, 8)
  assert.equal((await get('/cities/suzhou')).metrics.length, 6)
  const checks = []
  for (const left of Object.keys(samples)) {
    for (const { slug: right } of cities) {
      if (right === left) continue
      const body = await get('/compare?left=' + left + '&right=' + right)
      assert.equal(body.leftCity.slug, left)
      assert.equal(body.rightCity.slug, right)
      assert.equal(body.metrics.length, 6)
      for (const [idx, [code, name]] of indicators.entries()) {
        const row = body.metrics.find(m => m.code === code)
        assert.equal(row.name, name)
        assert.equal(row.status, samples[right] ? 'COMPARABLE' : 'MISSING')
        for (const [side, slug] of [['left', left], ['right', right]]) {
          if (!samples[slug]) { assert.equal(row[side], null); continue }
          const v = row[side]
          assert.equal(v.numericValue, samples[slug][idx])
          assert.equal(v.period, '2025全年')
          assert.equal(v.unit, '元/人·年')
          assert.equal(v.scope, '全市常住居民（城乡合计）')
          assert.equal(v.method, '住户收支与生活状况调查，年度人均金额')
          assert.equal(v.sourceUrl, samples[slug][2])
          assert.equal(v.checkedAt, '2026-12-06')
        }
      }
      checks.push(body)
    }
  }
  for (const [params, status] of [['left=beijing&right=beijing', 400], ['left=unknown&right=shanghai', 404], ['left=beijing', 400]]) {
    assert.equal((await fetch(api + '/compare?' + params)).status, status)
  }
  if (reports.length) assert.deepEqual(checks, reports[0])
  reports.push(checks)
}
if (out) await writeFile(out + '/household-api.json', JSON.stringify(reports[0], null, 2))

const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const browser = await chromium.launch({ channel: 'msedge', headless: true })
try {
  const page = await browser.newPage({ reducedMotion: 'reduce' })
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  for (const width of [1440, 390]) {
    await page.setViewportSize({width, height: width === 390 ? 844 : 900})
    await page.goto(site + '/compare?left=beijing&right=shanghai')
    for (const [idx, [code, name]] of indicators.entries()) {
      const section = page.locator('#' + code)
      await page.locator('.dimensions a[href="#' + code + '"]').click()
      await section.getByRole('heading', {name, exact:true}).waitFor()
      for (const [n, slug] of ['beijing', 'shanghai'].entries()) {
        const card = section.locator('article').nth(n)
        assert.equal(await card.locator('.number').innerText(), String(samples[slug][idx]))
        assert.match(await card.locator('.numeric-observation').innerText(), /2025全年/)
        assert.match(await card.locator('.numeric-observation').innerText(), /元\/人·年/)
        assert.deepEqual(await card.locator('meter').evaluate(m => [m.value, m.max]), [samples[slug][idx], samples.shanghai[idx]])
        assert.equal(await card.locator('a').getAttribute('href'), samples[slug][2])
      }
      await page.evaluate(() => document.fonts.ready)
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
      if (out) await page.screenshot({path: out + '/' + code + '-' + width + '.png'})
    }
  }
  await page.getByLabel('城市二').selectOption('guangzhou')
  await page.getByRole('button', {name:'查看生活图鉴'}).click()
  await page.locator('#cost .missing').waitFor()
  assert.equal(await page.locator('#cost meter, #employment meter').count(), 0)
  await page.getByLabel('城市二').selectOption('suzhou')
  await page.getByRole('button', {name:'查看生活图鉴'}).click()
  await page.locator('#cost meter').first().waitFor()
  await page.getByRole('navigation', {name:'对比城市阅读'}).locator('a[href="/explore/stories/suzhou"]').click()
  await page.locator('#story-title').waitFor()
  await page.goBack()
  await page.locator('#cost .number').last().waitFor()
  assert.equal(await page.locator('#cost .number').last().innerText(), '50196')
  assert.deepEqual(errors, [])
  console.log('PASS real HTTP: 21 pairs per endpoint, metadata, missing sides, errors; Edge 1440/390, numeric meters, city change and story return.')
} finally {
  await browser.close()
}
