import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir,writeFile} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true});let page=await browser.newPage();const base=process.env.UI_BASE_URL||'http://127.0.0.1:5186',out=process.env.UI_SCREENSHOT_DIR,results=[],errors=[]
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='warning'&&m.text().includes('Failed to resolve component'))errors.push(m.text())})
await page.route(url=>url.pathname.startsWith('/api/'),r=>r.fulfill({status:503,json:{}}))
try{
 const imageRequests=[];page.on('request',r=>{if(r.resourceType()==='image')imageRequests.push(new URL(r.url()).pathname)})
 await page.setViewportSize({width:1440,height:700});await page.goto(base+'/',{waitUntil:'networkidle'});await page.locator('.home').waitFor()
 assert.ok((await page.locator('.city figure').first().boundingBox()).y>700)
 const beijingCover='/images/story-covers/beijing-hutong.jpg'
 assert.ok(!imageRequests.includes(beijingCover),'offscreen preview should not compete with hero')
 await page.locator('.city figure').first().scrollIntoViewIfNeeded();await page.locator('.city figure img').first().waitFor();await page.locator('.city figure img').first().evaluate(el=>el.decode());assert.ok(imageRequests.includes(beijingCover))
 for(const width of [390,1440])for(const [route,selector,name] of [['/','.hero-photo','hero'],['/','.city figure','preview'],['/living/room-for-everyday','.living-page>figure','article']]){
  await page.close();page=await browser.newPage();page.setDefaultTimeout(8000);page.on('pageerror',e=>errors.push(e.message));console.log(name,width);await page.setViewportSize({width,height:900});await page.goto(base+route);const figure=page.locator(selector).first(),img=figure.locator('img');await figure.scrollIntoViewIfNeeded();await img.waitFor();await img.evaluate(el=>el.decode());await page.waitForTimeout(500)
  const source=await img.getAttribute('src'),before=(await img.boundingBox()).height
  const pattern=new URL(source,base).href;await page.route(pattern,r=>r.abort());await page.reload();await page.locator(selector).first().scrollIntoViewIfNeeded();const fallback=page.locator(selector).first().locator('.fallback');await fallback.waitFor();const after=(await fallback.boundingBox()).height
  results.push({name,width,before,after,pass:Math.abs(before-after)<2});await page.unroute(pattern)
 }
 await page.goto(base+'/explore?city=shanghai');await page.locator('.city-detail').waitFor();await page.locator('.sources summary').click();assert.ok(await page.locator('.sources a[target=_blank][rel="noopener noreferrer"]').count()>0);assert.ok((await page.locator('.sources small').allTextContents()).every(t=>t.includes('核验：')))
 await page.getByRole('link',{name:'阅读 上海 的住宅故事 ↗',exact:true}).click();await page.locator('.story-sources').waitFor();assert.ok(await page.locator('.story-sources ol li a').count()>0)
 await page.goto(base+'/living/objects-that-stay');await page.locator('.living-reading').waitFor();assert.equal(await page.locator('.living-reading section').last().locator('ul li span').count(),1);assert.equal(await page.locator('.living-reading section').last().locator('ul li a').count(),0)
 // A completed static directory is reused on SPA story/back; no dynamic API cache.
 await page.close();page=await browser.newPage();let cityRequests=0
 page.on('request',r=>{if(new URL(r.url()).pathname==='/data/explore-cities.json')cityRequests++})
 await page.addInitScript(()=>{const Native=window.IntersectionObserver;window.__activeObservers=new Set();window.IntersectionObserver=class extends Native{constructor(...args){super(...args);window.__activeObservers.add(this)}disconnect(){window.__activeObservers.delete(this);super.disconnect()}}})
 await page.goto(base+'/explore?city=shanghai');await page.locator('.city-detail').waitFor();await page.getByRole('link',{name:'阅读 上海 的住宅故事 ↗',exact:true}).click();await page.locator('.story').waitFor();await page.goBack();await page.locator('.city-detail').waitFor();assert.equal(cityRequests,1)
 await page.locator('.site-brand').first().click();await page.locator('.home').waitFor();await page.evaluate(()=>{window.__departingObservers=[...window.__activeObservers]});await page.getByRole('link',{name:'开始风险学习 →',exact:true}).click();await page.waitForURL('**/login?**');await page.locator('#username').waitFor();assert.equal(await page.evaluate(()=>window.__departingObservers.some(observer=>window.__activeObservers.has(observer))),false)
 console.log('PASS SPA static reuse and reveal observer teardown')
 if(out){await mkdir(out,{recursive:true});await writeFile(out+'/components.json',JSON.stringify({results,errors,sourceChecks:3},null,2))}
 console.log(JSON.stringify({results,errors}));assert.deepEqual(errors,[]);assert.ok(results.every(r=>r.pass),'Image failure changes reserved height')
}finally{await browser.close()}
