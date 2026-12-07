import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
const {chromium} = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const browser = await chromium.launch({channel: process.env.PLAYWRIGHT_CHANNEL || 'msedge'})
const base = process.env.UI_BASE_URL || 'http://127.0.0.1:6193'
try {
  const page = await browser.newPage({reducedMotion:'reduce'})
  const api = [], errors = []
  page.on('request', r => { if (new URL(r.url()).pathname.startsWith('/api/')) api.push(r.url()) })
  page.on('pageerror', e => errors.push(e.message))
  const results = page.getByRole('list', {name:'检索结果'})
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({width, height:900})
    await page.goto(base)
    if (width < 768) await page.getByRole('button',{name:'菜单',exact:true}).click()
    await page.getByRole('link',{name:'知识检索',exact:true}).click()
    await page.getByText('找到 33 条内容',{exact:true}).waitFor()
    assert.equal(await results.getByRole('listitem').count(),33)
    const search = page.getByRole('searchbox',{name:'关键词'})
    await search.fill('北京 四合院')
    assert.ok(await results.getByRole('link',{name:'从一扇门，读懂一座院'}).isVisible())
    await page.getByRole('button',{name:'Living',exact:true}).click()
    await page.getByText('找到 0 条内容',{exact:true}).waitFor()
    await page.getByText(/没有匹配内容/).waitFor()
    await page.getByRole('button',{name:'清除',exact:true}).click()
    await search.fill('居住好物')
    await page.getByText('找到 4 条内容',{exact:true}).waitFor()
    await page.getByRole('button',{name:'清除',exact:true}).click()
    await page.getByRole('button',{name:'Learn',exact:true}).click()
    await page.getByText('找到 5 条内容',{exact:true}).waitFor()
    assert.equal(await results.getByRole('link').count(),5)
    await search.fill('押金')
    await page.getByText('找到 1 条内容',{exact:true}).waitFor()
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await results.getByRole('link').click()
    await page.waitForURL(u=>u.pathname==='/login' && u.searchParams.get('redirect')==='/dashboard')
  }
  // No authentication fixtures. Catalogue failure is injected only in this subtest.
  await page.route('**/data/explore-cities.json',r=>r.fulfill({status:503,body:''}))
  await page.goto(base+'/search')
  await page.getByText(/城市档案加载失败/).waitFor()
  await page.getByText('找到 25 条内容',{exact:true}).waitFor()
  await page.unroute('**/data/explore-cities.json')
  await page.getByRole('button',{name:'重新加载'}).click()
  await page.getByText('找到 33 条内容',{exact:true}).waitFor()
  await page.setViewportSize({width:1440,height:900})
  const destinations = await results.locator('h2 a').evaluateAll(nodes=>nodes.map(a=>[a.getAttribute('href'),a.textContent]))
  assert.equal(destinations.length,28)
  for(const [href,title] of destinations) {
    await page.goto(new URL(href,base).href, {waitUntil:'domcontentloaded'})
    const expected = href.startsWith('/explore?') ? title.split(' · ')[0] : title
    await page.getByRole('heading',{name:expected,exact:true}).waitFor()
  }
  assert.deepEqual(api,[]); assert.deepEqual(errors,[])
  console.log('PASS public search: 33 results, all 28 public destinations, category and multi-term filters, empty state, clear, login return, retry, 1440/390/320px, no API requests')
} finally { await browser.close() }
