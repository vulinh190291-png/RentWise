import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {readFile,mkdir} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const data=JSON.parse(await readFile(new URL('../public/data/explore-cities.json',import.meta.url),'utf8')).cities
const browser=await chromium.launch({channel:'msedge',headless:true}),page=await browser.newPage()
const base=process.env.UI_BASE_URL||'http://127.0.0.1:5182',out=process.env.UI_SCREENSHOT_DIR
const codes=['geography','housing','cost','transport','employment','culture'],names=['地理环境','住房建筑','居住成本','交通通勤','就业发展','文化生活']
const value=(id,code)=>{const c=data.find(c=>c.id===id);if(!['beijing','shanghai','suzhou'].includes(id)||!['geography','housing','culture'].includes(code))return null;const s=c.sources[code==='geography'?0:1];return {textValue:c[code],numericValue:null,period:'UNSPECIFIED',unit:'定性描述',scope:code==='geography'?'城市背景':c.housingTitle,method:'官方资料摘要',sourceTitle:s.title,sourceUrl:s.url,checkedAt:s.checkedAt}}
try{
page.setDefaultTimeout(8000)
const errors=[];page.on('pageerror',e=>errors.push(e.message))
await page.route('**/api/content/**',async r=>{const u=new URL(r.request().url());if(u.pathname.endsWith('/cities'))return r.fulfill({json:data.map(c=>({slug:c.id,name:c.name}))});const l=u.searchParams.get('left'),right=u.searchParams.get('right');return r.fulfill({json:{metrics:codes.map((code,i)=>({code,name:names[i],kind:[2,3,4].includes(i)?'NUMBER':'TEXT',left:value(l,code),right:value(right,code),status:value(l,code)&&value(right,code)?'INCOMPARABLE':'MISSING'}))}})})
for(const width of [1440,1024,390,320]){await page.setViewportSize({width,height:900});await page.goto(base+'/compare');await page.locator('.compare-section').last().waitFor();assert.equal(await page.locator('.compare-section').count(),6);for(const section of await page.locator('.compare-section').all())await section.scrollIntoViewIfNeeded();for(const img of await page.locator('.compare-section img').all()){
  await img.scrollIntoViewIfNeeded()
  await page.waitForFunction(el=>el.hasAttribute('src'),await img.elementHandle())
  await img.evaluate(e=>e.decode())
  }await page.evaluate(()=>scrollTo(0,0));assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);if(out){await mkdir(out,{recursive:true});await page.screenshot({path:`${out}/compare-fixture-${width}.png`,fullPage:true})}}
const geography = page.locator('#geography')
await page.locator('.compare-intro img').evaluate(el=>el.decode())
await geography.getByText(data[0].climate,{exact:false}).waitFor()
assert.doesNotMatch(await geography.innerText(),/统计时期|单位 \/ 口径|定性描述|UNSPECIFIED/)
assert.equal(await geography.locator('.geography-source time').count(),2)
await geography.locator('summary').first().click()
assert.equal(await geography.locator('.credit-details a:visible').count(),2)
await geography.locator('summary').first().click()
await page.getByLabel('城市二').selectOption('suzhou');await page.waitForFunction(()=>document.querySelectorAll('.compare-section').length===0);await page.getByRole('button',{name:'查看生活图鉴'}).click();await page.locator('.compare-section').last().waitFor();assert.equal(await page.locator('.city-return a[href="/explore/stories/suzhou"]').count(),1)
await page.getByLabel('城市二').selectOption('guangzhou');await page.getByRole('button',{name:'查看生活图鉴'}).click();await page.locator('.compare-section').last().waitFor();assert.equal(await page.locator('.number').count(),0)
// Contemporary housing notes are independent of missing or historical API text.
const housing = page.locator('#housing')
assert.equal(await housing.locator('.missing').count(), 0)
assert.match(await housing.innerText(), /国贸/)
assert.match(await housing.innerText(), /海珠/)
assert.doesNotMatch(await housing.innerText(), /四合院/)
assert.equal(await housing.locator('.cityscape').count(), 2)
assert.match(await housing.locator('.cityscape img').last().getAttribute('alt'), /广州/)
await housing.locator('summary').last().click()
assert.equal(await housing.locator('.credit-details a:visible').count(), 2)
await housing.locator('summary').last().click()
for(const [l,r] of [['shanghai','beijing'],['huangshan','lijiang'],['beijing','lijiang'],['suzhou','harbin'],['guangzhou','xiamen']]){
  await page.goto(base+'/compare?left='+l+'&right='+r)
  await page.locator('#culture h2').waitFor()
  for(const [i,slug] of [l,r].entries()){
    const city=data.find(c=>c.id===slug)
    const card=geography.locator('article').nth(i)
    await card.getByText(city.climate,{exact:false}).waitFor()
    assert.equal(await card.locator('.geography-source a').getAttribute('href'),city.sources[0].url)
    const img=card.locator('img')
    await img.scrollIntoViewIfNeeded()
    await page.waitForFunction(el=>el.hasAttribute('src'),await img.elementHandle())
    await img.evaluate(el=>el.decode())
    assert.equal(await img.getAttribute('src'),'/images/geography/'+slug+'.jpg')
  }
  const commute=page.locator('#transport')
  assert.equal(await commute.locator('meter,.number').count(),0)
  const routes=[l,r].filter(c=>['lijiang','huangshan'].includes(c)).length
  assert.equal(await commute.locator('.route-example .missing').count(),routes)
  assert.equal(await commute.locator('.commute-values').count(),2-routes)
  assert.equal(await commute.locator('a[href*="huiyan.baidu.com"]').count(),routes===2?0:1)
  if(l==='shanghai'){
    assert.deepEqual(await commute.locator('strong').allTextContents(),['37.17','10.09','41.96','12.21'])
    assert.match(await housing.locator('h4').first().textContent(),/黄浦江/)
    assert.match(await housing.locator('h4').last().textContent(),/国贸/)
    const culture=page.locator('#culture')
    assert.match(await culture.locator('article').first().innerText(),/海派/)
    assert.match(await culture.locator('article').last().innerText(),/国家大剧院/)
    assert.doesNotMatch(await culture.innerText(),/石库门|四合院/)
    assert.equal(await culture.locator('.reading-sources a').count(),5)
  }
}
// Optional media and the directory can fail independently of the API and calculator.
await page.route('**/images/geography/beijing.jpg',r=>r.fulfill({status:404}),{times:1})
await page.route('**/data/explore-cities.json',r=>r.fulfill({status:503}),{times:1})
await page.goto(base+'/compare?left=beijing&right=lijiang')
await geography.locator('article').first().scrollIntoViewIfNeeded()
await geography.locator('.fallback').waitFor()
assert.match(await geography.innerText(),/华北平原/)
assert.equal(await geography.locator('.geography-source a').count(),1)
assert.equal(await geography.locator('article').last().locator('.missing').count(),1)
assert.equal(await page.locator('.dimensions a').count(),6)
// Synthetic numbers exercise rendering rules only; no synthetic values enter the database.
const numeric={textValue:null,numericValue:123,period:'2025全年',unit:'元/人·年',scope:'夹具全市',method:'夹具住户调查',sourceTitle:'测试资料',sourceUrl:'https://example.invalid/',checkedAt:'2026-12-08'}
for(const [status,right,label] of [
 ['DIFFERENT_PERIOD',{...numeric,period:'2024全年'},'统计时期不同'],
 ['INCOMPARABLE',{...numeric,scope:'夹具城镇'},'口径不足或不同'],
 ['INCOMPARABLE',{...numeric,method:'夹具其他方法'},'口径不足或不同'],
 ['MISSING',null,'资料待补充'],
]){
 const pattern='**/api/content/compare?**'
 const handler=r=>r.fulfill({json:{metrics:[{code:'cost',name:'全体居民人均消费支出',kind:'NUMBER',status,left:numeric,right}]}})
 await page.route(pattern,handler)
 await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname==='/api/content/compare'),page.getByRole('button',{name:'查看生活图鉴'}).click()])
 const section=page.locator('#cost')
 await section.getByText(label,{exact:false}).waitFor()
 assert.equal(await section.locator('meter').count(),0)
 const second=section.locator('article').nth(1)
 if(right){await second.getByText(right.period,{exact:true}).waitFor();assert((await second.locator('dl').innerText()).includes(right.method));assert((await second.locator('dl').innerText()).includes(right.scope))}
 else {await second.locator('.missing').waitFor();assert.equal(await second.locator('.number').count(),0)}
 await page.unroute(pattern,handler)
}
// Never combine a live observation with a fallback mean from a different sample.
const livePattern='**/api/content/compare?**'
const partial=r=>r.fulfill({json:{metrics:[{code:'transport',name:'交通通勤',kind:'NUMBER',status:'MISSING',left:numeric,right:null}]}})
await page.route(livePattern,partial)
await page.getByRole('button',{name:'查看生活图鉴'}).click()
await page.locator('#transport .number').waitFor()
assert.equal(await page.locator('#transport .commute-values,#transport .route-example,#transport meter').count(),0)
await page.unroute(livePattern,partial)
await page.route('**/api/content/**',r=>r.fulfill({status:503,json:{}}));await page.getByRole('button',{name:'查看生活图鉴'}).click();await page.getByRole('alert').waitFor();await page.getByRole('button',{name:'重试'}).waitFor()
await page.goto(base+'/');await page.getByRole('button',{name:'菜单',exact:true}).click();await page.getByRole('navigation',{name:'主导航'}).getByRole('link',{name:'Compare',exact:true}).click();await page.waitForURL('**/compare')
await page.emulateMedia({reducedMotion:'reduce'});assert.equal(await page.evaluate(()=>matchMedia('(prefers-reduced-motion:reduce)').matches),true)
assert.deepEqual(errors,[]);console.log('PASS Compare fixture UI: four widths, six dimensions, selection/stale-clear; different periods, scopes, methods and missing values render without meters; retry control, mobile home navigation, story links and reduced motion. NOT real service acceptance.')
}finally{await browser.close()}
