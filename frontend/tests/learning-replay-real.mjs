// Opt in for TWO new synthetic accounts on a local_run.py isolated instance only.
// Forward actual writes once. Drop selected browser responses AFTER the server returned 200.
import assert from 'node:assert/strict'
import { randomBytes } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const env = process.env
const root = fileURLToPath(new URL('../../', import.meta.url))
const evidence = { kind: 'Real HTTP via isolated Vite + Gateway, deliberate response loss', time: new Date().toISOString(), status: 'incomplete', accounts: [] }
let stage = 'isolation preflight'
let runId
let out
let browser

function verifyState() {
  assert(env.RENTWISE_REAL_TEST === '1' && env.RW_RUN_DIR && env.UI_SCREENSHOT_DIR && env.PLAYWRIGHT_MODULE)
  assert(/^[a-z][a-z0-9_]{0,31}$/.test(env.RW_DB_SUFFIX || ''))
  const state = JSON.parse(readFileSync(join(env.RW_RUN_DIR, 'state.json'), 'utf8'))
  assert(state.status === 'ready' && state.phase === 'serving' && ['business', 'demo'].includes(state.mode))
  assert(state.dbSuffix === env.RW_DB_SUFFIX && state.dbPort === Number(env.RW_DB_PORT || 3306))
  assert(/^[a-f0-9]{32}$/.test(state.run) && (!runId || runId === state.run))
  assert(resolve(state.logs) === resolve(env.RW_RUN_DIR, state.run))
  assert(env.UI_BASE_URL === 'http://127.0.0.1:' + state.ports.frontend)
  const seen = new Set()
  for (const role of ['frontend', 'gateway', 'learning', 'profile', 'content', 'map']) {
    const port = state.ports[role]
    assert(Number.isInteger(port) && port > 0 && port <= 65535 && !seen.has(port))
    assert(!env['RW_' + role.toUpperCase() + '_PORT'] || Number(env['RW_' + role.toUpperCase() + '_PORT']) === port)
    seen.add(port)
    assert(state.children[role])
  }
  for (const pid of [state.supervisorPid, ...Object.values(state.children)]) {
    assert(Number.isSafeInteger(pid) && pid > 1)
    process.kill(pid, 0) // liveness only
  }
  if (!runId) {
    const status = JSON.parse(execFileSync(process.platform === 'win32' ? 'python' : 'python3',
      ['-B', 'tools/local_run.py', 'status'], { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 15000 }))
    assert(status.supervisorRunning && status.run === state.run && status.status === 'ready')
    runId = state.run
    evidence.run = runId
    evidence.frontendPort = state.ports.frontend
  }
  return env.UI_BASE_URL
}

async function exercise() {
  const base = verifyState()
  out = env.UI_SCREENSHOT_DIR
  await mkdir(out, { recursive: true })
  const { chromium } = createRequire(import.meta.url)(env.PLAYWRIGHT_MODULE)
  browser = await chromium.launch({ channel: 'msedge', headless: true })
  evidence.browser = browser.version()
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce', serviceWorkers: 'block' })
  page.setDefaultTimeout(15000)
  const button = name => page.getByRole('button', { name, exact: true })
  const click = name => button(name).click()
  const yes = '需要进一步澄清', no = '不需要进一步澄清'
  const errors = []
  page.on('pageerror', e => errors.push(e.name))
  page.on('framenavigated', frame => {
    if (frame === page.mainFrame()) evidence.lastPage = new URL(frame.url()).pathname
  })
  page.on('response', response => {
    const path = new URL(response.url()).pathname
    if (path.startsWith('/api/') && response.status() === 401) evidence.unauthorizedPath = path
  })
  const pendingEmpty = () => page.evaluate(() => sessionStorage.getItem('rentwise_training_pending_submission') === null)
  const capture = async label => {
    await page.locator('.answer-options').evaluate(node => node.scrollIntoView({ block: 'center' }))
    await page.screenshot({ path: join(out, label + '.png') })
  }

  // Only one explicitly armed POST can leave the tab at a time. No redirects or transport retries.
  let armed
  await page.route('**/*', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin !== base) return route.abort()
    if (request.method() === 'GET') return route.continue()
    const action = armed
    armed = undefined
    if (!action || request.method() !== 'POST' || url.pathname !== action.path || url.search) {
      errors.push('unexpected write')
      return route.abort()
    }
    try {
      verifyState()
      const payload = action.path.endsWith('/answers') ? request.postDataJSON() : undefined
      const reply = await route.fetch({ maxRedirects: 0, maxRetries: 0, timeout: 12000 })
      if (reply.status() !== 200) evidence.httpFailure = reply.status()
      assert(reply.status() === 200)
      const envelope = await reply.json()
      assert(envelope.success && envelope.data)
      if (action.drop) await route.abort('connectionreset')
      else await route.fulfill({ response: reply })
      action.resolve({ data: envelope.data, payload })
    } catch (error) {
      action.reject(error)
      await route.abort().catch(() => {})
    }
  })
  async function post(path, trigger, drop = false) {
    const waiting = Promise.withResolvers()
    armed = { ...waiting, path: '/api/' + path, drop }
    const timer = setTimeout(() => waiting.reject(new Error('write timeout')), 20000)
    try {
      const [result] = await Promise.all([waiting.promise, trigger()])
      return result
    } finally {
      armed = undefined
      clearTimeout(timer)
    }
  }
  async function get(path, trigger) {
    const [reply] = await Promise.all([page.waitForResponse(r => new URL(r.url()).pathname === '/api/' + path), trigger()])
    assert(reply.status() === 200)
    const json = await reply.json()
    assert(json.success && json.data)
    return json.data
  }
  async function logout() {
    await page.locator('.learning-return').click()
    await click('退出登录')
    await page.waitForURL(base + '/')
    assert(await pendingEmpty())
    assert(await page.evaluate(() => !sessionStorage.getItem('rentwise_access_token')))
  }
  let firstTraining
  for (const label of ['A', 'B']) {
    const first = label === 'A'
    const row = { account: label, replayed: [] }
    evidence.accounts.push(row)
    stage = label + ' registration'
    const username = 'rw_ui_' + randomBytes(10).toString('hex')
    const password = randomBytes(20).toString('hex')
    await page.goto(base + '/register?redirect=/diagnosis')
    await page.getByLabel('用户名', { exact: true }).fill(username)
    await page.getByLabel('密码', { exact: true }).fill(password)
    await page.getByLabel('确认密码', { exact: true }).fill(password)
    const registered = await post('auth/register', () => page.locator('.register-button').click())
    row.userId = registered.data.id
    assert(Number.isSafeInteger(row.userId) && row.userId > 0)
    if (!first) assert(row.userId !== evidence.accounts[0].userId)
    stage = label + ' login'
    await page.waitForURL(url => url.pathname === '/login')
    await page.locator('#username').fill(username)
    await page.locator('#password').fill(password)
    await post('auth/login', () => page.locator('.login-button').click())
    await page.waitForURL(base + '/diagnosis')
    stage = label + ' diagnosis start'
    const { data: diagnosis } = await post('diagnosis/start', () => click('开始学习诊断'))
    assert(diagnosis.userId === row.userId && diagnosis.cases.length === 10)
    row.sessionId = diagnosis.sessionId
    const path = 'diagnosis/' + row.sessionId
    const ids = new Set()
    let correct = 0
    for (let n = 1; n <= 10; n++) {
      stage = label + ' diagnosis ' + n
      const drop = first && (n === 1 || n === 10)
      await click(yes)
      const original = await post(path + '/answers', () => click('提交答案'), drop)
      assert(original.data.caseId === diagnosis.cases[n - 1].caseId && Number.isSafeInteger(original.data.answerId))
      assert(original.payload.caseId === original.data.caseId && original.payload.selectedClarify === true)
      if (drop) {
        await button('重试本题提交').waitFor()
        assert(await button(no).isDisabled() && await button(yes).isDisabled())
        await capture('diagnosis-lost-' + n)
        const retry = await post(path + '/answers', () => click('重试本题提交'))
        assert.deepEqual(retry, original)
        row.replayed.push({ question: n, answerId: retry.data.answerId, sameResultAndPayload: true })
      }
      ids.add(original.data.answerId)
      if (original.data.correct) correct++
      if (n < 10) await click('下一题')
    }
    assert(ids.size === 10)
    stage = label + ' diagnosis finish'
    const finished = await post(path + '/finish', () => click('完成诊断'))
    assert(finished.data.syncStatus === 'SYNCED' && finished.data.profile.topics.length === 5)
    await page.getByText('本次答对 ' + correct + ' / 10 题').waitFor()
    row.uniqueDiagnosisAnswers = ids.size
    row.correct = correct
    stage = label + ' training'
    const recommendation = await get('training/next', () => page.goto(base + '/training'))
    row.trainingCase = recommendation.trainingCase.caseId
    assert(recommendation.userId === row.userId)
    if (!first) assert(row.trainingCase === evidence.accounts[0].trainingCase)
    await button(yes).waitFor()
    for (const choice of [yes, no]) {
      assert(await button(choice).isEnabled() && (await button(choice).getAttribute('aria-pressed')) === 'false')
    }
    if (!first) await capture('training-second-owner')
    await click(first ? yes : no)
    const submitted = await post('training/answers', () => click('提交答案'), true)
    assert(submitted.payload.caseId === row.trainingCase && submitted.payload.selectedClarify === first)
    assert(submitted.data.answer.caseId === row.trainingCase && submitted.payload.requestId)
    row.trainingAnswerId = submitted.data.answer.answerId
    await button('安全重试本次提交').waitFor()
    assert(!await pendingEmpty())
    if (first) {
      firstTraining = submitted.payload.requestId
      await logout()
      row.clearedAtLogout = true
    } else {
      assert(firstTraining !== submitted.payload.requestId)
      row.independentRequest = true
      stage = 'B training refresh + same request'
      const current = await get('users/me', () => page.reload())
      assert(current.id === row.userId)
      await button('安全重试本次提交').waitFor()
      assert(await button(no).isDisabled() && (await button(no).getAttribute('aria-pressed')) === 'true')
      await capture('training-refresh')
      const retry = await post('training/answers', () => click('安全重试本次提交'))
      assert.deepEqual(retry.payload, submitted.payload)
      assert.deepEqual(retry.data.answer, submitted.data.answer)
      assert(retry.data.syncStatus === 'SYNCED')
      await page.locator('.feedback-area').waitFor()
      assert(await pendingEmpty())
      row.replayedTraining = true
      stage = 'B assessment'
      await page.goto(base + '/assessment')
      const start = await post('assessment/start', () => click('开始五题测评'))
      assert(start.data.userId === row.userId && start.data.cases.length === 5)
      for (let i = 0; i < 5; i++) {
        await click(yes)
        if (i < 4) await click('下一题')
      }
      const final = await post('assessment/' + start.data.sessionId + '/finish', () => click('提交全部答案'))
      assert(final.data.syncStatus === 'SYNCED')
      await page.getByText('阶段测评完成', { exact: true }).waitFor()
      stage = 'B profile and history'
      const profile = await get('profile/me', () => click('查看学习画像'))
      assert(profile.userId === row.userId && profile.topics.length === 5)
      assert.deepEqual(profile.topics, final.data.profile.topics)
      row.profileTopics = profile.topics.length
      await page.locator('.learning-return').click()
      const stats = await get('learning/history/stats', () => click('查看学习记录与错题'))
      assert(stats.total === 16)
      await page.getByText(/累计 16 题/).waitFor()
      row.historyTotal = stats.total
      await click('退出登录')
      await page.waitForURL(base + '/')
    }
  }
  verifyState()
  assert.deepEqual(errors, [])
  evidence.status = 'passed'
}

try {
  await exercise()
  console.log('PASS real browser, two isolated accounts, diagnosis and training replay, assessment, profile and history')
} catch (error) {
  evidence.failure = { stage, kind: error.name, line: error.stack?.match(/learning-replay-real\.mjs:(\d+)/)?.[1] }
  console.error('INCOMPLETE', stage, error.name, evidence.failure.line || '', evidence.httpFailure || '')
  process.exitCode = 1
} finally {
  await browser?.close()
  if (out) await writeFile(join(out, 'learning-replay-real.json'), JSON.stringify(evidence, null, 2) + '\n')
}
