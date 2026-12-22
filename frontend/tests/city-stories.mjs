import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir} from 'node:fs/promises'
const require=createRequire(import.meta.url)
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
const out=process.env.UI_SCREENSHOT_DIR
const base=process.env.UI_BASE_URL||'http://127.0.0.1:5174'
const chapters={beijing:4,shanghai:4,suzhou:4,guangzhou:3,xiamen:3,lijiang:3,huangshan:2,harbin:2}
try {
 const page=await browser.newPage({reducedMotion:'reduce'})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.setDefaultTimeout(8000)
 for(const [width,height] of [[1440,900],[1024,768],[390,844],[320,568]]) {
  for(const [id,count] of Object.entries(chapters)){
   await page.setViewportSize({width,height})
   await page.goto(base+'/explore/stories/'+id)
   await page.locator('#story-title').waitFor()
   assert.equal(await page.locator('.reading .copy section').count(),count,id)
   const sources=await page.locator('.story-sources a').evaluateAll(links=>links.map(a=>a.href))
   assert.ok(sources.length && sources.every(url=>url.startsWith('https://')))
   const references=await page.locator('.passage a').evaluateAll(links=>links.map(a=>[a.textContent,a.href]))
   assert.ok(references.length)
   for(const [label,url] of references) assert.equal(url,sources[Number(label.match(/\d+/)[0])-1])
   assert.equal(await page.locator('.top a').getAttribute('href'),'/explore?city='+id)
   assert.equal(await page.locator('.related-reading a').first().getAttribute('href'),'/compare?left='+id)
   const photos=page.locator('.story figure')
   assert.equal(await photos.count(),3)
   assert.equal(await photos.last().locator('img').getAttribute('src'),null,'off-screen photo should wait')
   for(const photo of await photos.all()){
    await photo.scrollIntoViewIfNeeded()
    const img=photo.locator('img')
    await img.waitFor({state:'visible'})
    const valid=await img.evaluate(async el=>{
     await el.decode()
     return (
      !!el.alt && el.naturalWidth===Number(el.getAttribute('width')) && el.naturalHeight===Number(el.getAttribute('height')) &&
      Math.abs(el.clientWidth/el.clientHeight-el.naturalWidth/el.naturalHeight)<0.01)
    })
    assert.ok(valid,id+' at '+width+' image size / ratio')
    const credit=photo.locator('summary')
    assert.ok((await credit.innerText()).includes('CC'))
    await credit.press('Enter')
    const links=photo.locator('details[open] a')
    assert.equal(await links.count(),2)
    for(const a of await links.all()) assert.match(await a.getAttribute('href'),/^https:\/\//)
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),id+' at '+width+' expanded')
    await credit.press('Enter')
   }
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),id+' at '+width)
   if(out){
    await mkdir(out,{recursive:true})
    await page.evaluate(()=>scrollTo(0,0))
    await page.screenshot({path:`${out}/story-${id}-${width}.png`,fullPage:true})
   }
  }
 }
 await page.emulateMedia({reducedMotion:'no-preference'})
await page.goto(base+'/explore/stories/beijing');await page.getByRole('link',{name:'下一篇 · 上海'}).click();await page.waitForFunction(()=>document.activeElement?.id==='story-title');await page.getByRole('link',{name:'上一篇 · 北京'}).click()
await page.getByRole('link',{name:'下一篇 · 上海'}).click();await page.getByRole('link',{name:'下一篇 · 苏州'}).click();await page.waitForFunction(()=>document.activeElement?.id==='story-title');await page.getByRole('link',{name:'下一篇 · 广州'}).click()
await page.getByRole('heading',{name:'在街道与屋檐之间生活'}).waitFor()
await page.getByRole('link',{name:'下一篇 · 厦门'}).click()
await page.getByRole('heading',{name:'海风吹过的居住空间'}).waitFor()
for (const [city, title] of [
 ['丽江', '山水之间的院落生活'],
 ['黄山', '白墙黛瓦下的居住智慧'],
 ['哈尔滨', '当居住遇见漫长的冬天'],
]) {
 await page.getByRole('link', {name: '下一篇 · ' + city}).click()
 await page.getByRole('heading', {name: title, exact: true}).waitFor()
}
assert.equal(await page.getByRole('link',{name:/下一篇/}).count(),0)
await page.getByRole('link',{name:'上一篇 · 黄山'}).click()
await page.route('**/images/story-insets/*.jpg',r=>r.abort())
await page.goto(base+'/explore/stories/huangshan')
await page.locator('.story .inset').last().waitFor()
assert.equal(await page.locator('.story .inset').count(),2)
for (const photo of await page.locator('.story .inset').all()) {
 await photo.scrollIntoViewIfNeeded()
 await photo.locator('.fallback').waitFor()
}
assert.equal(await page.locator('.passage p').count(),4)
await page.unroute('**/images/story-insets/*.jpg')
await page.route('**/images/stories/*.jpg',r=>r.abort())
for(const id of ['beijing','shanghai','suzhou']){await page.goto(base+'/explore/stories/'+id);await page.getByText('摄影暂时无法加载').waitFor();await page.getByRole('heading',{name:'资料来源与阅读边界'}).waitFor();assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)}
await page.goto(base+'/explore/stories/unknown');await page.getByText('故事尚未发布').waitFor()
await page.getByRole('link',{name:'← 返回城市目录'}).click();await page.locator('.city-choice').first().waitFor();assert.equal(await page.locator('.city-choice').count(),8)
await page.locator('.city-choice').first().click();await page.getByRole('link',{name:'阅读 北京 的住宅故事 ↗'}).click();await page.locator('#story-title').waitFor()
await page.locator('.top a').click()
await page.getByRole('heading',{name:'北京',exact:true}).waitFor()
assert.deepEqual(errors,[]);console.log('PASS stories: 8 cities, 4 viewports, source references, 24 photo placements at original ratios, keyboard credits, lazy loading and fallbacks, navigation/focus, unknown route, directory entry.')
}finally{await browser.close()}
