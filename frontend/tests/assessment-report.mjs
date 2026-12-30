// Real browser + intercepted fixtures only. Never send a request to an actual service.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { join } from 'node:path'
import { mkdir } from 'node:fs/promises'

const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const base = new URL(process.env.FRONTEND_URL || 'http://127.0.0.1:5173')
assert.ok(['localhost', '127.0.0.1'].includes(base.hostname))
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const sessionId = 72
const names = [
  ['DEPOSIT_RETURN', '押金返还'], ['EARLY_TERMINATION', '提前退租'],
  ['REPAIR_RESPONSIBILITY', '维修责任'], ['COST_BEARING', '费用承担'], ['BREACH_LIABILITY', '违约责任'],
]
const cases = names.map(([topic], i) => ({
  caseId: 1 + i * 2, topic, difficulty: 'EASY', clauseText: '模拟测评条款', question: '合同条件是否需要进一步核对？',
}))
const topics = names.map(([topic, topicName], i) => ({
  topic, topicName, masteryScore: 73 + i, level: 'NORMAL', consecutiveWrong: 0, lastDifficulty: 'EASY',
}))
const snapshot = { sessionId, profileRevision: 16, topics }
const profile = { userId: 42, topics: topics.map(t => ({ ...t, masteryScore: 51 })) }
const nextTraining = { userId: 42, topic: names[0][0], difficulty: 'EASY', trainingCase: cases[0], reason: '模拟训练建议' }
const items = ['TRAINING', 'ASSESSMENT', 'ASSESSMENT'].map((source, i) => ({
  source, id: i + 1, caseId: 1, topic: names[0][0], difficulty: 'EASY',
  sessionId: i === 2 ? sessionId : null, correct: i !== 2, answeredAt: '2026-12-22T10:00:00Z',
}))

async function exercise(width) {
  const page = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 900 }, reducedMotion: 'reduce' })
  const calls = [], errors = []
  const button = name => page.getByRole('button', { name, exact: true })
  const report = page.getByRole('region', { name: '阶段测评报告' })
  const status = match => report.getByText(match).first().waitFor()
  async function capture(name) {
    await page.locator('.el-message').first().waitFor({ state: 'hidden' })
    await report.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'instant' }))
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
    assert.ok(await report.evaluate(el => {
      const { top, bottom } = el.getBoundingClientRect()
      return top >= 0 && bottom <= innerHeight
    }))
    if (process.env.RW_ARTIFACT_DIR) {
      await mkdir(process.env.RW_ARTIFACT_DIR, { recursive: true })
      await page.screenshot({ path: join(process.env.RW_ARTIFACT_DIR, name + '-' + width + '.png') })
    }
  }
  let outcome = 404, gate
  page.setDefaultTimeout(6500)
  page.on('pageerror', e => errors.push(e.message))
  await page.addInitScript(() => {
    if (location.pathname !== '/login') sessionStorage.setItem('rentwise_access_token', 'fixture-learning')
  })
  await page.route(url => url.pathname.startsWith('/api/'), async route => {
    const req = route.request()
    const path = new URL(req.url()).pathname
    const reply = (data, status = 200) => route.fulfill({ status, json: { success: status === 200, data, message: 'fixture' } })
    if (path === '/api/users/me') return reply({ id: 42, username: 'fixture', role: 'LEARNER' })
    if (path === '/api/profile/me') return reply(profile)
    if (path === '/api/training/next') return reply(nextTraining)
    if (path === '/api/assessment/start') return reply({ userId: 42, sessionId, cases })
    if (path === '/api/assessment/72/finish') return reply({
      userId: 42, sessionId, syncStatus: 'SYNCED', profile: { userId: 42, topics }, nextTraining,
    })
    if (path === '/api/learning/history') return reply({ page: 0, size: 10, total: 3, items })
    if (path === '/api/learning/history/stats') return reply({ total: 3, correct: 2, incorrect: 1 })
    if (/^\/api\/learning\/history\/[123]$/.test(path)) return reply({
      record: items[Number(path.at(-1)) - 1], selectedClarify: true, currentCase: { ...cases[0], explanation: '模拟解析' },
    })
    if (path !== '/api/me/assessments/72/report') {
      errors.push('unexpected path ' + path)
      return reply(null, 404)
    }
    calls.push(req.method())
    if (req.postData() !== null || new URL(req.url()).search || !req.headers().authorization) errors.push('report request envelope')
    if (gate) await gate.promise
    if (outcome === 'lost') return route.abort('connectionreset')
    if (outcome === 'partial') return reply({ ...snapshot, topics: topics.slice(1) })
    if (outcome === 'duplicate') return reply({ ...snapshot, topics: topics.map(() => topics[0]) })
    if (outcome === 'other') return reply({ ...snapshot, sessionId: 999 })
    return reply(outcome === 200 ? snapshot : null, outcome)
  })

  await page.goto(base.origin + '/assessment')
  await button('开始五题测评').click()
  for (let i = 0; i < 5; i++) {
    await button('需要进一步澄清').click()
    await button(i < 4 ? '下一题' : '提交全部答案').click()
  }
  await page.getByText('阶段测评完成', { exact: true }).waitFor()
  assert.deepEqual(calls, [])
  assert.equal(await button('查看测评报告').count(), 1, 'completed assessment must expose report lookup')
  await button('查看测评报告').click()
  await button('保存测评报告').waitFor()
  assert.deepEqual(calls, ['GET'])
  gate = Promise.withResolvers()
  outcome = 202
  const started = page.waitForRequest(r => r.method() === 'POST' && r.url().endsWith('/report'))
  await button('保存测评报告').focus()
  await page.keyboard.press('Enter')
  await started
  await page.keyboard.press('Enter')
  gate.resolve()
  gate = null
  await status(/正在确认/)
  assert.equal(await report.locator('dd').count(), 0)
  assert.equal(await button('保存测评报告').count(), 0)
  outcome = 200
  await button('重新查询报告').click()
  await status(/报告已归档/)
  assert.deepEqual(calls, ['GET', 'POST', 'GET'])
  assert.deepEqual(await report.locator('dd').allTextContents(), topics.map(t => t.masteryScore + '%'))
  await capture('assessment')

  await page.goto(base.origin + '/dashboard')
  await button('查看学习记录与错题').click()
  for (const index of [0, 1]) {
    const item = page.locator('#answer-journal li').nth(index)
    await item.getByRole('button', { name: '查看详情' }).click()
    await item.getByText(/模拟解析/).waitFor()
    assert.equal(await button('查看测评报告').count(), 0)
  }
  await button('复习错题').click()
  outcome = 502
  await button('查看测评报告').click()
  await status(/无法查询/)
  for (const incomplete of ['partial', 'duplicate', 'other']) {
    outcome = incomplete
    await button('重新查询报告').click()
    await status(/无法查询/)
    assert.equal(await report.locator('dd').count(), 0)
    assert.equal(await button('保存测评报告').count(), 0)
  }
  outcome = 404
  await button('重新查询报告').click()
  await button('保存测评报告').waitFor()
  outcome = 'lost'
  await button('保存测评报告').click()
  await status(/无法确认保存结果/)
  assert.equal(await button('保存测评报告').count(), 0)
  outcome = 200
  await button('重新查询报告').click()
  await status(/报告已归档/)
  assert.deepEqual(await report.locator('dd').allTextContents(), topics.map(t => t.masteryScore + '%'))
  assert.deepEqual(calls.slice(3), ['GET', 'GET', 'GET', 'GET', 'GET', 'POST', 'GET'])
  await capture('history')

  for (const [code, msg] of [[503, /未开放/], [425, /画像正在同步/], [409, /版本/], [403, /无权/], [200, /报告已归档/]]) {
    await button('收起测评报告').click()
    outcome = 404
    await button('查看测评报告').click()
    await button('保存测评报告').waitFor()
    outcome = code
    await button('保存测评报告').click()
    await status(msg)
    assert.equal(await report.locator('dd').count(), code === 200 ? 5 : 0)
  }
  await button('收起测评报告').click()
  outcome = 200
  gate = Promise.withResolvers()
  const late = page.waitForRequest(r => r.url().endsWith('/report'))
  await button('查看测评报告').click()
  await late
  const received = page.waitForResponse(r => r.url().endsWith('/report'))
  await page.evaluate(() => sessionStorage.setItem('rentwise_access_token', 'different-fixture'))
  gate.resolve()
  await received
  await report.waitFor({ state: 'hidden' })
  assert.equal(await report.locator('dd').count(), 0)
  gate = null
  outcome = 401
  await page.reload()
  await button('查看学习记录与错题').click()
  await button('复习错题').click()
  await button('查看测评报告').click()
  await page.waitForURL('**/login?redirect=*')
  assert.equal(await page.evaluate(() => !!sessionStorage.getItem('rentwise_access_token')), false)
  assert.deepEqual(errors, [])
  console.log('PASS simulated Edge width', width, 'assessment & history, GET-first, explicit POST, 202, replay, 401/403/404/409/425/502/503, stale identity, 5 valid topics')
  await page.close()
}

try {
  console.log('HTTP fixtures only; Edge', browser.version())
  for (const width of [390, 1440]) await exercise(width)
} finally {
  await browser.close()
}
