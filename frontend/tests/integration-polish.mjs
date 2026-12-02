// Visual/interaction fixtures only. Never calls a real auth, learning or content backend.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir,readFile,writeFile} from 'node:fs/promises'
import path from 'node:path'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const base=process.env.UI_BASE_URL||'http://127.0.0.1:5184'
const out=process.env.UI_SCREENSHOT_DIR
const captureOnly=process.env.POLISH_CAPTURE_ONLY==='1'
assert.ok(out,'UI_SCREENSHOT_DIR must point to the persistent evidence folder')
await mkdir(out,{recursive:true})
const cities=JSON.parse(await readFile(new URL('../public/data/explore-cities.json',import.meta.url),'utf8')).cities
const topics=['DEPOSIT_RETURN','EARLY_TERMINATION','REPAIR_RESPONSIBILITY','COST_BEARING','BREACH_LIABILITY']
const scores=[42,65,78,50,90]
const profile={userId:42,topics:topics.map((topic,i)=>({topic,masteryScore:scores[i],level:'NORMAL',consecutiveWrong:0,lastDifficulty:'EASY'}))}
const trainingCase={caseId:1,topic:topics[0],difficulty:'EASY',clauseText:'界面验收夹具：租约约定退租后按双方确认的交接情况退还押金。',question:'是否需要进一步澄清？'}
const codes=['geography','housing','cost','transport','employment','culture']
const names=['地理环境','住房建筑','居住成本','交通通勤','就业发展','文化生活']
const metrics=codes.map((code,i)=>({code,name:names[i],kind:code==='cost'?'NUMBER':'TEXT',status:code==='cost'?'COMPARABLE':'MISSING',left:code==='cost'?{textValue:null,numericValue:1200,period:'UI_FIXTURE',unit:'测试单位',scope:'仅界面验收',method:'夹具',sourceTitle:'UI fixture · 非真实城市统计',sourceUrl:'https://example.com',checkedAt:'2026-11-29'}:null,right:code==='cost'?{textValue:null,numericValue:900,period:'UI_FIXTURE',unit:'测试单位',scope:'仅界面验收',method:'夹具',sourceTitle:'UI fixture · 非真实城市统计',sourceUrl:'https://example.com',checkedAt:'2026-11-29'}:null}))
const browser=await chromium.launch({channel:'msedge',headless:true})
let checks=0
const errors=[],network=[],screens=[]
async function setup(page){
 page.on('pageerror',e=>errors.push(e.message))
 page.on('request',r=>{if(/webapi\.amap\.com/.test(r.url()))network.push('unexpected map SDK')})
 await page.route(url=>url.pathname.startsWith('/api/'),r=>{
  const p=new URL(r.request().url()).pathname
  const reply=data=>r.fulfill({json:{success:true,data,message:'UI fixture'}})
  if(p==='/api/content/cities')return r.fulfill({json:cities.map(c=>({slug:c.id,name:c.name}))})
  if(p==='/api/content/compare')return r.fulfill({json:{metrics}})
  if(p==='/api/users/me')return reply({id:42,username:'视觉验收夹具',role:'LEARNER'})
  if(p==='/api/profile/me')return reply(profile)
  if(p==='/api/training/next')return reply({userId:42,topic:topics[0],difficulty:'EASY',reason:'界面验收夹具 · 非真实推荐',learningCard:null,trainingCase})
  return r.fulfill({status:503,json:{success:false,data:null,message:'Unexpected request blocked by visual fixture'}})
 })
}
async function scrollRead(page){
 await page.evaluate(async()=>{for(let y=0;y<document.documentElement.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,70))}scrollTo(0,0)})
 await page.waitForTimeout(600)
 await page.evaluate(()=>Promise.all([...document.images].map(img=>img.decode().catch(()=>{}))))
}
try{
 const page=await browser.newPage({viewport:{width:1440,height:1000}})
 page.setDefaultTimeout(9000);await setup(page)
 const routes=[['home','/'],['explore','/explore?city=beijing'],['living','/living'],['story','/explore/stories/shanghai'],['living-article','/living/room-for-everyday'],['compare-fixture','/compare'],['login','/login'],['dashboard-fixture','/dashboard'],['learn-fixture','/training']]
 for(const width of process.env.POLISH_QUICK==='1'?[]:[1440,390,1024,320]){
  await page.setViewportSize({width,height:width<768?844:1000})
  for(const [name,route] of routes){
   await page.goto(base+'/')
   await page.evaluate(auth=>{sessionStorage.clear();if(auth)sessionStorage.setItem('rentwise_access_token','polish-ui-fixture')},name.includes('dashboard')||name.includes('learn'))
   await page.goto(base+route)
   if(name==='compare-fixture')await page.locator('.compare-section').last().waitFor()
   if(name==='dashboard-fixture')await page.locator('.topic-row').last().waitFor()
   if(name==='learn-fixture')await page.locator('.answer-options').waitFor()
   await scrollRead(page)
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,`${name}/${width} overflow`);checks++
   if([1440,390].includes(width)){
    const file=`${name}-${width}.png`;await page.screenshot({path:path.join(out,file),fullPage:true});screens.push({file,route,width,evidence:name.includes('fixture')?'HTTP fixture':'local static content; no map SDK'})
   }
   if(!captureOnly&&name==='compare-fixture'){
    assert.deepEqual(await page.locator('meter').evaluateAll(els=>els.map(e=>e.value)),[1200,900]);assert.equal(await page.locator('meter').count(),2);checks++
   }
   if(!captureOnly&&name==='dashboard-fixture'){
    assert.deepEqual(await page.locator('.topic-header strong').allTextContents(),scores.map(s=>s+'%'));checks++
   }
  }
 }
 if(!captureOnly){
  await page.goto(base+'/');await page.evaluate(()=>sessionStorage.clear());await page.setViewportSize({width:390,height:844});await page.goto(base+'/')
  await page.locator('.home .city').first().waitFor();const reveal=page.locator('[data-reveal]').last();assert.ok(await page.locator('[data-reveal]').count()>3,'shared editorial reveal must be wired');checks++
  await reveal.locator('a').first().focus();await page.waitForTimeout(550)
  assert.notEqual(await reveal.getAttribute('data-reveal'),'pending','keyboard focus must reveal content');checks++
  await page.emulateMedia({reducedMotion:'reduce'});await page.waitForFunction(()=>document.querySelectorAll('[data-reveal="pending"]').length===0)
  assert.equal(await page.locator('[data-reveal="pending"]').count(),0,'live reduced-motion change must reveal every pending element');checks++
  await page.goto(base+'/compare');await page.locator('.compare-section').last().waitFor();await scrollRead(page)
  assert.equal(await page.locator('meter').first().evaluate(e=>getComputedStyle(e).animationName),'none');checks++
  await page.goto(base+'/living');await page.getByRole('button',{name:'生活方式',exact:true}).click();await page.waitForFunction(()=>document.querySelectorAll('.living-row').length===4);assert.equal(await page.locator('.living-row').count(),4);checks++
  await page.getByRole('link',{name:'把片刻户外，放进一天里。 ↗',exact:true}).click();await page.locator('.living-reading').waitFor();checks++
  // No IntersectionObserver must leave Compare usable (previous code throws here).
  const fallback=await browser.newPage();await setup(fallback)
  await fallback.addInitScript(()=>{delete window.IntersectionObserver})
  await fallback.goto(base+'/compare');await fallback.locator('.compare-section').last().waitFor();assert.equal(await fallback.locator('[role="alert"]').count(),0);checks++
  await fallback.close()
 }
 assert.deepEqual(errors,[]);assert.deepEqual(network,[])
 await writeFile(path.join(out,'evidence.json'),JSON.stringify({browser:await browser.version(),platform:process.platform,viewportSimulation:true,base,captureOnly,checks,screens,errors,network,scope:'No real authentication, learning writes, database checks or map acceptance.'},null,2))
 console.log(JSON.stringify({captureOnly,checks,screenshots:screens.length,errors}))
}finally{await browser.close()}
