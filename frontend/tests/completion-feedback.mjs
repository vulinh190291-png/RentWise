// Exercise the Vue pages with HTTP fixtures. No backend writes.
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { mkdir } from 'node:fs/promises'
import { join } from 'node:path'

const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const base = process.env.FRONTEND_URL || 'http://127.0.0.1:5182'
const topics = ['DEPOSIT_RETURN', 'EARLY_TERMINATION', 'REPAIR_RESPONSIBILITY', 'COST_BEARING', 'BREACH_LIABILITY']
const pending = { factsCommitted: true, syncStatus: 'PENDING', recoveryAction: 'REPLAY_SAME_REQUEST_OR_RECOVER_OUTBOX' }
const browser = await chromium.launch({ channel: 'msedge', headless: true })

async function exercise(kind, width, outcomes) {
  const diagnosis = kind === 'diagnosis'
  const sessionId = diagnosis ? 31 : 52
  const cases = Array.from({ length: diagnosis ? 10 : 5 }, (_, i) => ({
    caseId: i + 1, topic: topics[i % topics.length], difficulty: 'EASY',
    clauseText: '夹具条款', question: '是否需要澄清？',
  }))
  const page = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 900 }, reducedMotion: 'reduce' })
  const calls = [], errors = []
  let starts = 0, answers = 0, release
  page.on('pageerror', error => errors.push(error.message))
  const button = name => page.getByRole('button', { name, exact: true })
  await page.addInitScript(() => {
    if (!sessionStorage.getItem('fixture-started')) {
      sessionStorage.setItem('fixture-started', '1')
      sessionStorage.setItem('rentwise_access_token', 'ui-fixture')
    }
  })
  await page.route('**/api/**', async route => {
    const req = route.request()
    const path = new URL(req.url()).pathname
    const reply = (status, data, message = 'fixture') => route.fulfill({ status, json: { success: status === 200, data, message } })
    if (path === '/api/users/me') return reply(200, { id: 42, username: 'fixture', role: 'LEARNER' })
    if (path === `/api/${kind}/start`) {
      starts++
      return reply(200, { userId: 42, sessionId, cases })
    }
    if (diagnosis && path === `/api/diagnosis/${sessionId}/answers`) {
      answers++
      return reply(200, { ...req.postDataJSON(), correct: true, answerId: answers })
    }
    if (path === `/api/${kind}/${sessionId}/finish`) {
      const outcome = outcomes[calls.length]
      calls.push({ path, method: req.method(), body: req.postData() })
      await new Promise(resolve => { release = resolve })
      if (outcome === 'lost') return route.abort('connectionreset')
      if (outcome === 'bare') return reply(504, null)
      if (outcome === 'incomplete') return reply(502, { ...pending, factsCommitted: false })
      if (outcome === 'pending') return reply(503, pending)
      if (outcome === 'conflict') return reply(409, null, '完成载荷冲突')
      if (outcome === 'invalid') return reply(400, null, '会话校验失败')
      if (outcome === 'unauthorized') return reply(401, null)
      return reply(200, { userId: 42, sessionId, syncStatus: 'SYNCED',
        profile: { topics: topics.map(topic => ({ topic, topicName: topic, masteryScore: 60 })) },
        plan: { focusTopic: topics[0] }, nextTraining: { topic: topics[0], reason: '夹具推荐' } })
    }
    errors.push('unexpected API ' + path)
    return reply(404, null)
  })

  await page.goto(base + '/' + kind)
  await button(diagnosis ? '开始学习诊断' : '开始五题测评').click()
  for (const [i] of cases.entries()) {
    await button(i % 2 ? '不需要进一步澄清' : '需要进一步澄清').click()
    if (diagnosis) await button('提交答案').click()
    if (i < cases.length - 1) await button('下一题').click()
  }
  let saved = false
  for (const [i, outcome] of outcomes.entries()) {
    const finish = button(i ? '再次确认结果' : diagnosis ? '完成诊断' : '提交全部答案')
    const request = page.waitForRequest(req => req.url().endsWith('/finish'))
    await finish.click()
    await request
    await finish.dispatchEvent('click')
    assert.equal(calls.length, i + 1)
    release()
    if (outcome === 'synced') {
      await page.getByText(diagnosis ? '学习诊断已完成' : '阶段测评完成', { exact: true }).waitFor()
      assert(await button('查看学习画像').isVisible())
    } else if (outcome === 'unauthorized') {
      await page.waitForURL('**/login?redirect=*')
    } else {
      const messages = { pending: '答案已保存，结果正在同步。', conflict: '提交被拒绝（409）。完成载荷冲突',
        invalid: '提交被拒绝（400）。会话校验失败' }
      const message = messages[outcome] || (saved ? '答案已保存，本次暂时无法确认同步结果。' : '暂时无法确认提交结果。')
      await page.getByText(message, { exact: true }).waitFor()
      if (outcome === 'pending') saved = true
      assert(await button('需要进一步澄清').isDisabled())
      if (!diagnosis) assert(await button('上一题').isDisabled())
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false)
      if (outcome === 'pending' && process.env.UI_SCREENSHOT_DIR) {
        await mkdir(process.env.UI_SCREENSHOT_DIR, { recursive: true })
        await button('再次确认结果').scrollIntoViewIfNeeded()
        await page.screenshot({ path: join(process.env.UI_SCREENSHOT_DIR, `${kind}-pending-${width}.png`) })
      }
    }
  }
  assert.equal(starts, 1)
  assert.equal(answers, diagnosis ? 10 : 0)
  assert.equal(calls.length, outcomes.length)
  assert.equal(calls[0].method, 'POST')
  if (diagnosis) assert.equal(calls[0].body, null)
  else assert.deepEqual(JSON.parse(calls[0].body), { answers: cases.map((item, i) => ({ caseId: item.caseId, selectedClarify: i % 2 === 0 })) })
  for (const call of calls) assert.deepEqual(call, calls[0])
  assert.deepEqual(errors, [])
  await page.close()
  console.log('PASS', kind, width, outcomes.join(' → '))
}

try {
  for (const kind of ['assessment', 'diagnosis']) {
    await exercise(kind, 1440, ['synced'])
    await exercise(kind, 1440, ['lost', 'bare', 'incomplete', 'pending', 'lost', 'synced'])
    await exercise(kind, 390, ['pending', 'synced'])
    await exercise(kind, 390, ['conflict'])
  }
  await exercise('assessment', 390, ['invalid'])
  await exercise('diagnosis', 390, ['unauthorized'])
} finally {
  await browser.close()
}
