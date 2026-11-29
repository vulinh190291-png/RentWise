// Read-only live content checks. No interception, auth tokens or database writes.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir,writeFile} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true}),base=process.env.UI_BASE_URL||'http://127.0.0.1:5182',out=process.env.UI_SCREENSHOT_DIR
if(!out)throw Error('Set UI_SCREENSHOT_DIR to a local evidence directory')
await mkdir(out,{recursive:true})
const evidence={mode:'REAL read-only HTTP, no mocks',browser:browser.version(),checks:[],requests:[],pageErrors:[]}
try{
 const page=await browser.newPage();page.setDefaultTimeout(12000)
 page.on('pageerror',e=>evidence.pageErrors.push(e.message));page.on('response',r=>{const path=new URL(r.url()).pathname;if(path.startsWith('/api/content/'))evidence.requests.push({path,status:r.status()})})
 await page.goto(base+'/explore?city=suzhou');await page.getByRole('link',{name:'将 苏州 放入城市比较 ↗',exact:true}).click();await page.locator('.compare-section').last().waitFor();assert.equal(await page.getByLabel('城市一',{exact:true}).inputValue(),'suzhou');evidence.checks.push('Explore -> Compare carries Suzhou; live metrics rendered')
 await page.getByRole('link',{name:'返回 苏州 城市档案 ↗',exact:true}).click();await page.getByRole('heading',{name:'苏州',exact:true}).waitFor();evidence.checks.push('Compare -> correct city profile')
 for(const width of [1440,390]){
  await page.setViewportSize({width,height:900})
  for(const [name,route] of [['compare','/compare?left=shanghai&right=suzhou'],['story','/explore/stories/suzhou'],['living','/living/a-moment-outside'],['city','/explore?city=beijing']]){
   await page.goto(base+route);await page.locator('h1').first().waitFor();if(name==='compare')await page.locator('.compare-section').last().waitFor();if(name==='city')await page.locator('.city-detail').waitFor()
   for(const img of await page.locator('img').all()){await img.scrollIntoViewIfNeeded();await img.evaluate(e=>e.decode().catch(()=>{}))}
   for(const section of await page.locator('.compare-section,.related-reading').all())await section.scrollIntoViewIfNeeded()
   await page.waitForTimeout(400);assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)
   await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:`${out}/real-${name}-${width}.png`,fullPage:true});evidence.checks.push(`${name} ${width}px no horizontal overflow; screenshot`)
  }
 }
 await page.goto(base+'/compare?left=shanghai&right=suzhou');await page.locator('.compare-section').last().waitFor();await page.locator('.dimension-learn').first().click();await page.waitForURL('**/login?**');assert.equal(new URL(page.url()).searchParams.get('redirect'),'/dashboard');evidence.checks.push('Live Compare -> Learn login guard preserves Dashboard destination')
 assert.ok(evidence.requests.length>0&&evidence.requests.every(r=>r.status===200));assert.deepEqual(evidence.pageErrors,[]);evidence.status='passed';console.log(`PASS ${evidence.checks.length} live read-only cross-business checks; ${evidence.requests.length} HTTP 200 content requests`)
}catch(error){evidence.status='failed';evidence.failure=String(error);throw error}
finally{await writeFile(`${out}/cross-business-real.json`,JSON.stringify(evidence,null,2));await browser.close()}
