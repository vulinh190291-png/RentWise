import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { mkdir } from 'node:fs/promises'
import { join } from 'node:path'

const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const base = process.env.FRONTEND_URL || 'http://127.0.0.1:18992'
const browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHANNEL || 'msedge' })
const byButton = (where, name) => where.getByRole('button', { name, exact: true })
const cities = [{ slug: 'shanghai', name: '上海' }, { slug: 'beijing', name: '北京' }]
const story = '/explore/stories/beijing'
const living = '/living/room-to-breathe'

// Browser fixtures exercise UI state and request payloads only. No requests reach a business service.
async function exercise(width) {
  const page = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 900 }, reducedMotion: 'reduce' })
  page.setDefaultTimeout(7000)
  const calls = []
  const errors = []
  let favorite = false, enabled = false, failList = true, failCities = false, visits = 0
  let plans = [{ id: 9, left: 'retired', right: 'beijing', savedAt: '2026-12-01T08:00:00Z' }]
  let history = []
  const article = { type: 'story', contentId: 'beijing', updatedAt: '2026-12-02T08:00:00Z' }
  const old = { ...article, type: 'living', contentId: 'retired-article' }
  page.on('pageerror', error => errors.push(error.message))
  await page.route(url => url.pathname.startsWith('/api/'), async route => {
    const req = route.request()
    const { pathname, searchParams } = new URL(req.url())
    const method = req.method()
    calls.push({ pathname, method })
    const reply = (data, status = 200) => route.fulfill({ status, json: { success: status === 200, data, message: 'fixture' } })
    if (pathname === '/api/auth/login') return reply({ accessToken: 'fixture-only' })
    if (pathname === '/api/users/me') return reply({ id: 1, username: '试读者', role: 'LEARNER' })
    if (pathname === '/api/profile/me') return reply(null, 404)
    if (pathname === '/api/content/cities') return route.fulfill({ status: failCities ? 503 : 200, json: cities })
    if (pathname === '/api/content/compare') return route.fulfill({ json: { metrics: [
      { code: 'cost', kind: 'NUMBER', name: '全体居民人均消费支出', status: 'MISSING', left: null, right: null },
    ] } })
    assert.ok(pathname.startsWith('/api/me/'), pathname)
    assert.equal(req.headers().authorization, 'Bearer fixture-only')
    const resource = pathname.slice('/api/me/'.length)
    if (resource === 'reading-preference') {
      if (method === 'PUT') enabled = req.postDataJSON().enabled
      return reply({ enabled })
    }
    if (resource.startsWith('favorites/')) {
      if (method === 'PUT' || method === 'DELETE') favorite = method === 'PUT'
      return reply({ saved: favorite })
    }
    if (resource.startsWith('reading-history/')) {
      const [, type, contentId] = resource.split('/')
      if (method === 'PUT') {
        assert.ok(enabled); visits++
        history = [{ type, contentId, updatedAt: article.updatedAt }, ...history.filter(i => i.type !== type || i.contentId !== contentId)]
      } else history = history.filter(i => i.type !== type || i.contentId !== contentId)
      return reply({ recorded: enabled })
    }
    if (resource.startsWith('compare-plans/')) {
      plans = plans.filter(p => p.id !== Number(resource.split('/')[1]))
      return reply(null)
    }
    if (resource === 'compare-plans' && method === 'POST') {
      assert.deepEqual(req.postDataJSON(), { left: 'beijing', right: 'shanghai' })
      const plan = { ...req.postDataJSON(), id: 2, savedAt: article.updatedAt }
      plans = [plan, ...plans.filter(p => p.id !== plan.id)]
      return reply(plan)
    }
    if (resource === 'reading-history' && method === 'DELETE') { history = []; return reply(null) }
    if (resource === 'favorites' && failList) { failList = false; return reply(null, 503) }
    const kind = searchParams.get('type')
    const items = resource === 'compare-plans' ? plans : (resource === 'favorites'
      ? [old, ...(favorite ? [article] : [])] : history).filter(i => !kind || i.type === kind)
    const pageNumber = Number(searchParams.get('page'))
    return reply({ page: pageNumber, size: 10, total: items.length, items: items.slice(pageNumber * 10, (pageNumber + 1) * 10) })
  })

  const library = page.locator('.personal-library'), actions = page.locator('.article-actions')
  await page.goto(base + story)
  await actions.getByRole('link', { name: '登录后收藏' }).click()
  await page.waitForURL(url => url.pathname === '/login')
  assert.equal(new URL(page.url()).searchParams.get('redirect'), story)
  assert.ok(!calls.some(c => c.pathname.startsWith('/api/me/')))
  await page.locator('#username').fill('fixture-user')
  await page.locator('#password').fill('fixture-password')
  await page.locator('button[type="submit"]').click()
  await byButton(actions, '收藏本文').waitFor()
  assert.equal(favorite, false)
  assert.equal(visits, 0)
  await byButton(actions, '收藏本文').focus()
  await page.keyboard.press('Enter')
  await byButton(actions, '取消收藏').waitFor()
  assert.equal(favorite, true)
  await page.goto(base + '/dashboard')
  await library.waitFor()
  assert.ok(!calls.some(c => c.pathname === '/api/me/favorites' || c.pathname === '/api/me/compare-plans'))
  await byButton(library, '我的收藏').click()
  await byButton(library, '重试读取列表').click()
  await library.getByRole('link', { name: /读懂一座院/ }).waitFor()
  await library.getByText(/retired-article · 内容暂不可用/).waitFor()
  await library.getByLabel('内容类型').selectOption('story')
  await library.getByRole('link', { name: /读懂一座院/ }).click()
  await page.waitForURL(url => url.pathname === story)
  await page.goBack()
  await library.getByRole('link', { name: /读懂一座院/ }).waitFor()
  assert.equal(await library.getByLabel('内容类型').inputValue(), 'story')
  const dir = process.env.UI_SCREENSHOT_DIR
  if (dir) {
    await mkdir(dir, { recursive: true })
    await page.evaluate(() => document.fonts.ready)
    await library.evaluate(el => el.scrollIntoView({ block: 'start', behavior: 'instant' }))
    await page.screenshot({ path: join(dir, 'workspace-fixture-' + width + '.png'), animations: 'disabled' })
  }
  await library.getByRole('button', { name: /^取消收藏/ }).click()
  await library.getByText('此内容分类暂时没有记录。').waitFor()
  assert.equal(favorite, false)
  await byButton(library, '最近阅读').click()
  await library.getByLabel('记录最近阅读').check()
  await library.getByText('已开启。').waitFor()
  await page.goto(base + living)
  await byButton(actions, '收藏本文').waitFor()
  await byButton(actions, '收藏本文').click()
  await byButton(actions, '取消收藏').waitFor()
  assert.equal(visits, 1)
  await page.goto(base + '/living/no-such-article')
  await page.getByRole('heading', { name: '专题尚未发布' }).waitFor()
  assert.equal(visits, 1)
  await page.goto(base + living)
  await actions.getByRole('link', {name:'最近阅读设置'}).click()
  await page.waitForURL(url => url.pathname === '/dashboard' && url.searchParams.get('workspace') === 'reading-history')
  await library.locator('a[href="' + living + '"]').waitFor()
  await byButton(library, '清空全部阅读历史').click()
  assert.equal(await byButton(library, '保留记录').evaluate(el => el === document.activeElement), true)
  await byButton(library, '保留记录').click()
  assert.equal(history.length, 1)
  await byButton(library, '清空全部阅读历史').click()
  await byButton(library, '确认清空').click()
  await library.getByText('还没有最近阅读记录。').waitFor()
  assert.equal(history.length, 0)
  await library.getByLabel('记录最近阅读').uncheck()
  await library.getByText(/已关闭，已有记录/).waitFor()

  await page.goto(base + '/compare?left=beijing&right=shanghai')
  await byButton(page, '保存比较方案').click()
  await page.getByText(/比较方案已保存/).waitFor()
  failCities = true
  await page.goto(base + '/dashboard?workspace=compare-plans')
  await byButton(library, '重试城市目录').waitFor()
  await library.getByRole('button', { name: /^删除方案/ }).first().waitFor()
  assert.equal(await library.locator('a[href*="/compare?"]').count(), 0)
  failCities = false
  await byButton(library, '重试城市目录').click()
  await library.getByText(/城市已不可用，方案暂不可恢复/).waitFor()
  await library.getByRole('link', { name: '北京 ↔ 上海' }).click()
  await byButton(page, '保存比较方案').waitFor()
  assert.equal(await page.getByLabel('城市一').inputValue(), 'beijing')
  assert.equal(await page.getByLabel('城市二').inputValue(), 'shanghai')
  await page.goto(base + '/compare?left=retired&right=beijing&from=saved')
  await page.getByText(/方案中的城市暂不可用/).waitFor()
  assert.equal(await byButton(page, '保存比较方案').count(), 0)
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
  assert.deepEqual(errors, [])
  await page.close()
}
async function verifySessionBoundary() {
  const page = await browser.newPage()
  page.setDefaultTimeout(7000)
  let pending
  let sent
  const requested = new Promise(resolve => { sent = resolve })
  await page.route(url => url.pathname.startsWith('/api/'), async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/reading-preference')) return route.fulfill({json:{success:true,data:{enabled:false}}})
    if (path.endsWith('/favorites/story/beijing') && !pending) {
      await new Promise(resolve => { pending = resolve; sent() })
    }
    return route.fulfill({status:401,json:{success:false,data:null}})
  })
  await page.goto(base + story)
  await page.evaluate(() => sessionStorage.setItem('rentwise_access_token','former-fixture'))
  await page.reload()
  await requested
  await page.evaluate(() => sessionStorage.setItem('rentwise_access_token','next-fixture'))
  pending()
  await page.getByText('暂时无法读取收藏状态。').waitFor()
  assert.equal(new URL(page.url()).pathname, story)
  assert.equal(await page.evaluate(() => sessionStorage.getItem('rentwise_access_token')), 'next-fixture')
  // An actual 401 for the current session still uses the established login return mechanism.
  await page.reload()
  await page.waitForURL(url => url.pathname === '/login')
  assert.equal(new URL(page.url()).searchParams.get('redirect'), story)
  assert.equal(await page.evaluate(() => sessionStorage.getItem('rentwise_access_token')), null)
  await page.close()
}

try {
  for (const width of [390, 1440]) await exercise(width)
  await verifySessionBoundary()
  console.log('PASS fixture 390/1440: guest return, favorites, reading opt-in/clear, retry, unavailable items, saved pair browser Back and current/stale session 401.')
} finally { await browser.close() }
