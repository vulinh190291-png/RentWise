// HTTP fixtures only. The report records outcomes, never tokens, request IDs or passwords.
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { mkdir, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { join } from 'node:path'

const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const base = new URL(process.env.UI_BASE_URL || 'http://127.0.0.1:5179')
assert(['127.0.0.1', 'localhost'].includes(base.hostname) && !base.username && !base.password)
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const out = process.env.UI_SCREENSHOT_DIR
const report = { kind: 'Edge with HTTP fixtures', browser: browser.version(), port: base.port, scenarios: [] }
const pendingKey = 'rentwise_training_pending_submission'
const topics = ['DEPOSIT_RETURN', 'EARLY_TERMINATION', 'REPAIR_RESPONSIBILITY', 'COST_BEARING', 'BREACH_LIABILITY']
const cases = Array.from({ length: 10 }, (_, i) => ({
  caseId: i + 1, topic: topics[i % 5], difficulty: 'EASY',
  clauseText: '浏览器验收样例，第 ' + (i + 1) + ' 题。', question: '需要进一步澄清吗？',
}))
const profile = userId => ({ userId, topics: topics.map(topic => ({
  topic, topicName: topic, masteryScore: 60, level: 'NORMAL', consecutiveWrong: 0, lastDifficulty: 'EASY',
})) })
const next = userId => ({
  userId, topic: topics[0], difficulty: 'EASY', trainingCase: cases[0], reason: '两位用户收到同一道训练题', learningCard: null,
})
const yes = '需要进一步澄清', no = '不需要进一步澄清'

async function run(name, test, width = 1440) {
  const page = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 900 }, reducedMotion: 'reduce' })
  const tokens = [randomUUID(), randomUUID()]
  const row = { name, width, passed: false }
  report.scenarios.push(row)
  page.setDefaultTimeout(7000)
  const errors = []
  page.on('pageerror', e => errors.push(e.name))
  await page.addInitScript(first => {
    if (!sessionStorage.getItem('fixture-started')) {
      sessionStorage.setItem('fixture-started', '1')
      sessionStorage.setItem('rentwise_access_token', first)
    }
  }, tokens[0])
  const button = name => page.getByRole('button', { name, exact: true })
  const pending = () => page.evaluate(key => sessionStorage.getItem(key), pendingKey)
  const navigate = async path => {
    await page.goto(base.origin + path)
    assert.equal(new URL(page.url()).origin, base.origin)
  }
  const capture = async label => {
    if (!out) return
    await page.locator('.answer-options').evaluate(element => element.scrollIntoView({ block: 'center' }))
    await page.screenshot({ path: join(out, name + '-' + label + '.png') })
  }
  const fixture = { page, row, button, pending, navigate, capture }
  await page.route(url => url.pathname.startsWith('/api/'), async route => {
    const request = route.request()
    const path = new URL(request.url()).pathname
    const id = 1 + tokens.findIndex(token => request.headers().authorization === 'Bearer ' + token)
    const reply = (data, status = 200) => route.fulfill({ status, json: { data, success: status === 200, message: 'fixture' } })
    if (path === '/api/auth/login') return reply({ accessToken: tokens[1], tokenType: 'Bearer', expiresIn: 3600 })
    if (!id) { errors.push('Missing fixture principal: ' + path); row.anonymous = path; return reply(null, 401) }
    if (path === '/api/users/me') return reply({ id, username: 'fixture' + id, role: 'LEARNER' })
    if (path === '/api/profile/me') {
      await fixture.profileGate?.()
      return reply(profile(id))
    }
    if (path === '/api/training/next') return reply({ ...next(id), trainingCase: cases[fixture.caseIndex ?? 0] })
    if (fixture.api) return fixture.api({ path, id, body: request.postDataJSON(), reply, lose: () => route.abort('connectionreset') })
    errors.push('Unexpected API')
    return reply(null, 404)
  })
  try {
    await test(fixture)
    assert.deepEqual(errors, [])
    row.passed = true
    console.log('PASS', name)
  } catch (error) {
    row.failure = error.name
    console.error('FAIL', name, error.name, error.stack?.split('\n').find(line => line.includes('learning-recovery.mjs:'))?.match(/mjs:\d+:\d+/)?.[0])
    process.exitCode = 1
  } finally {
    await page.close()
  }
}

async function switchUser(ctx, mode) {
  const { button, page, row, pending, navigate, capture } = ctx
  const calls = []
  let release
  ctx.api = async ({ path, id, body, reply, lose }) => {
    assert.equal(path, '/api/training/answers')
    calls.push({ id, body })
    if (id === 1) {
      if (mode === 'late') await new Promise(resolve => { release = resolve })
      else if (calls.length === 1) return lose()
      else if (mode === 'expired') return reply(null, 401)
    }
    if (id === 2 && mode === 'late' && calls.length === 2) return lose()
    return reply({ answer: { ...cases[0], correct: false, answerId: id },
      feedback: { correct: false, explanation: '用户 ' + id + ' 的反馈' }, updatedMastery: null,
      nextTraining: null, syncStatus: 'PENDING' })
  }
  await navigate('/training')
  await button(yes).click()
  const first = page.waitForRequest(r => r.url().endsWith('/training/answers'))
  await button('提交答案').click()
  await first
  if (mode !== 'late') await button('安全重试本次提交').waitFor()
  const cached = await pending()
  row.cacheContainsToken = await page.evaluate(value => value.includes(sessionStorage.getItem('rentwise_access_token')), cached)
  if (mode === 'refresh' || mode === 'changed' || mode === 'wrong-owner') {
    if (mode === 'changed') ctx.caseIndex = 1
    if (mode === 'wrong-owner') await page.evaluate(key => {
      const item = JSON.parse(sessionStorage.getItem(key))
      item.ownerId = 2
      sessionStorage.setItem(key, JSON.stringify(item))
    }, pendingKey)
    await page.reload()
    await button(yes).waitFor()
    if (mode === 'wrong-owner') {
      assert(!await pending() && await button(yes).isEnabled())
      return
    }
    row.recoveredOriginalCase = (await page.locator('.clause-box').innerText()) === cases[0].clauseText
    assert(row.recoveredOriginalCase)
    await button('安全重试本次提交').click()
    await page.getByText('用户 1 的反馈').waitFor()
    row.samePayload = calls.length === 2 && JSON.stringify(calls[0]) === JSON.stringify(calls[1])
    assert(row.samePayload && !row.cacheContainsToken && !await pending())
    return
  }
  if (mode === 'expired') {
    await button('安全重试本次提交').click()
    await page.waitForURL(url => url.pathname === '/login' && url.searchParams.get('redirect') === '/training')
  } else {
    await page.locator('.learning-return').click()
    await button('退出登录').click()
    await page.waitForURL(base.origin + '/')
    await page.locator('.site-account a[href^="/login"]').click()
  }
  row.clearedAtLogout = !await pending()
  await page.locator('#username').fill('fixture2')
  await page.locator('#password').fill(randomUUID())
  await page.locator('button[type=submit]').click()
  if (mode !== 'expired') {
    await page.locator('.site-account a[href="/dashboard"]').click()
    await button('开始自适应训练').click()
  }
  await button(no).waitFor()
  row.inheritedChoice = (await button(yes).getAttribute('aria-pressed')) === 'true'
  row.inheritedLock = await button(no).isDisabled()
  row.staleWarning = await page.locator('.el-message').filter({hasText:'提交结果尚未确认'}).count() > 0
  await capture('second-account')
  if (!row.inheritedLock) await button(no).click()
  await button(row.inheritedLock ? '安全重试本次提交' : '提交答案').click()
  if (mode === 'late') {
    await button('安全重试本次提交').waitFor()
    const secondPending = await pending()
    const firstResponse = page.waitForResponse(r => r.url().endsWith('/training/answers'))
    release()
    await (await firstResponse).finished()
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
    row.lateDidNotErase = !!secondPending && secondPending === await pending()
    await button('安全重试本次提交').click()
  }
  await page.getByText('用户 2 的反馈').waitFor()
  if (mode === 'late') row.secondReplayed = calls.length === 3 && JSON.stringify(calls[1]) === JSON.stringify(calls[2])
  const second = calls.at(-1)
  row.independentRequest = second.id === 2 && second.body.requestId !== calls[0].body.requestId
  assert(!row.cacheContainsToken && row.clearedAtLogout && !row.inheritedChoice && !row.inheritedLock && !row.staleWarning)
  assert(row.independentRequest && second.body.selectedClarify === false)
  assert.deepEqual(Object.keys(second.body).sort(), ['caseId', 'requestId', 'selectedClarify'])
  if (mode === 'late') assert(row.lateDidNotErase && row.secondReplayed)
}

async function diagnosis(ctx, conflict = false) {
  const { button, page, row, navigate, capture } = ctx
  const answers = new Map()
  let starts = 0, finishes = 0
  const attempts = []
  ctx.api = ({ path, body, reply, lose }) => {
    if (path === '/api/diagnosis/start') {
      starts++
      return reply({ cases, userId: 1, sessionId: 31 })
    }
    if (path === '/api/diagnosis/31/finish') {
      finishes++
      return reply({ sessionId: 31, userId: 1, syncStatus: 'SYNCED', profile: profile(1), plan: { focusTopic: topics[0] } })
    }
    assert.equal(path, '/api/diagnosis/31/answers')
    const { caseId, selectedClarify } = body
    attempts.push(body)
    if (conflict || (answers.has(caseId) && answers.get(caseId) !== selectedClarify)) return reply(null, 409)
    if (!answers.has(caseId)) {
      answers.set(caseId, selectedClarify)
      if (caseId === 1 || caseId === 10) return lose()
    }
    return reply({ answerId: caseId + 100, caseId, topic: cases[caseId - 1].topic, difficulty: 'EASY', correct: true })
  }
  await navigate('/diagnosis')
  await button('开始学习诊断').click()
  for (const { caseId } of cases) {
    await button(caseId % 2 ? yes : no).click()
    await button('提交答案').click()
    if (conflict) {
      await page.locator('.answer-feedback').waitFor()
      assert.match(await page.locator('.answer-feedback').innerText(), /409/)
      assert.equal(await button('下一题').count(), 0)
      return
    }
    if ([1, 10].includes(caseId)) {
      await page.locator('.answer-feedback').waitFor()
      row['choiceLocked' + caseId] = await button(yes).isDisabled() && await button(no).isDisabled()
      await capture('lost-' + caseId)
      assert(row['choiceLocked' + caseId])
      assert.equal(await page.locator('.el-progress').getAttribute('aria-valuenow'), String((caseId - 1) * 10))
      await button('重试本题提交').click()
    }
    await page.locator('.answer-feedback.el-alert--success').waitFor()
    assert.equal(await page.locator('.el-progress').getAttribute('aria-valuenow'), String(caseId * 10))
    await button(caseId === 10 ? '完成诊断' : '下一题').click()
  }
  await page.getByText('本次答对 10 / 10 题').waitFor()
  assert.deepEqual(attempts[0], attempts[1])
  assert.deepEqual(attempts[10], attempts[11])
  Object.assign(row, { starts, finishes, requests: attempts.length, fixtureFacts: answers.size })
  assert(starts === 1 && finishes === 1 && attempts.length === 12 && answers.size === 10)
}

try {
  if (out) await mkdir(out, { recursive: true })
  await run('logout-during-profile', async ctx => {
    const gate = Promise.withResolvers(), started = Promise.withResolvers()
    ctx.profileGate = () => { started.resolve(); return gate.promise }
    ctx.api = ({ reply }) => reply(null, 503)
    await ctx.navigate('/dashboard')
    await started.promise
    await ctx.button('退出登录').click()
    await ctx.page.waitForURL(base.origin + '/')
    const received = ctx.page.waitForResponse(r => new URL(r.url()).pathname === '/api/profile/me')
    gate.resolve()
    await received
    await ctx.page.waitForLoadState('networkidle')
    assert.equal(new URL(ctx.page.url()).pathname, '/')
  })
  for (const mode of ['logout', 'expired', 'late', 'refresh', 'changed', 'wrong-owner']) {
    await run('training-' + mode, ctx => switchUser(ctx, mode))
  }
  await run('training-legacy', async ({ page, navigate, button, pending }) => {
    await navigate('/')
    await page.evaluate(key => sessionStorage.setItem(key, JSON.stringify({
      requestId: crypto.randomUUID(), caseId: 1, selectedClarify: true,
    })), pendingKey)
    await navigate('/training')
    await button(yes).waitFor()
    assert(!await pending() && await button(yes).isEnabled())
  })
  await run('training-no-storage', async ({ page, navigate, button, pending }) => {
    await navigate('/training')
    await button(yes).click()
    await page.evaluate(() => { Storage.prototype.setItem = () => { throw new DOMException('quota', 'QuotaExceededError') } })
    await button('提交答案').click()
    await page.locator('.error-alert').waitFor()
    assert.match(await page.locator('.error-alert').innerText(), /浏览器存储/)
    assert(!await pending() && await button(no).isEnabled())
  })
  await run('diagnosis-replay', ctx => diagnosis(ctx), 390)
  await run('diagnosis-rejection', ctx => diagnosis(ctx, true))
} finally {
  await browser.close()
  if (out) await writeFile(join(out, 'learning-recovery.json'), JSON.stringify(report, null, 2) + '\n')
}
