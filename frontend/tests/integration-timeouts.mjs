// Targeted investigation, not real authentication. Preserve observations, do not extend deadlines.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir,writeFile} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const base=process.env.UI_BASE_URL||'http://127.0.0.1:5186',out=process.env.UI_SCREENSHOT_DIR
assert.ok(out);await mkdir(out,{recursive:true})
const browser=await chromium.launch({channel:'msedge',headless:true}),page=await browser.newPage({viewport:{width:390,height:900}}),scroll=[],errors=[]
page.setDefaultTimeout(7000);page.on('pageerror',e=>errors.push(e.message))
await page.route(url=>url.pathname.startsWith('/api/'),async r=>{
 const p=new URL(r.request().url()).pathname
 if(p==='/api/content/cities')return r.fulfill({json:[{slug:'guangzhou',name:'广州'},{slug:'harbin',name:'哈尔滨'}]})
 if(p==='/api/content/compare'){await new Promise(resolve=>setTimeout(resolve,350));return r.fulfill({json:{metrics:['geography','housing','cost','transport','employment','culture'].map(code=>({code,name:code,kind:'TEXT',status:'MISSING',left:null,right:null}))}})}
 if(p==='/api/auth/login')return r.fulfill({json:{success:true,data:{accessToken:'timeout-fixture'}}})
 if(p==='/api/users/me')return r.fulfill({json:{success:true,data:{id:42,username:'fixture',role:'LEARNER'}}})
 return r.fulfill({status:404,json:{success:false,data:null,message:'Profile not initialized for user 42'}})
})
try{
 for(const motion of ['no-preference','reduce'])for(let run=1;run<=3;run++){
  await page.emulateMedia({reducedMotion:motion});await page.goto(base+'/compare?left=guangzhou&right=harbin');await page.locator('.compare-section').last().waitFor();await page.locator('.related-reading').scrollIntoViewIfNeeded()
  const beforeClick=await page.evaluate(()=>scrollY)
  await page.evaluate(()=>{document.addEventListener('click',e=>{if(e.target.closest('a[href*=login],a[href*=dashboard]'))window.__clickY=scrollY},{capture:true,once:true})})
  await page.locator('.related-reading a').first().click();await page.waitForURL('**/login?**');const atNavigation=await page.evaluate(()=>window.__clickY)
  await page.goBack();await page.locator('.compare-section').last().waitFor()
  let originalPassed=true;try{await page.waitForFunction(y=>Math.abs(scrollY-y)<60,beforeClick)}catch{originalPassed=false}
  scroll.push({motion,run,beforeClick,atNavigation,restored:await page.evaluate(()=>scrollY),originalPassed})
 }
 await page.goto(base+'/login');await page.locator('#username').fill('fixture');await page.locator('#password').fill('fixture-password');await page.getByRole('button',{name:'登录，继续学习'}).click();await page.waitForURL('**/dashboard');await page.locator('.el-message').waitFor()
 await page.locator('.el-message').hover();await page.waitForTimeout(3300)
 const hoveredVisible=await page.locator('.el-message').isVisible();assert.equal(hoveredVisible,true)
 await page.mouse.move(0,899);await page.locator('.el-message').waitFor({state:'hidden'})
 const result={browser:await browser.version(),fixtures:true,scroll,message:{hoveredVisibleAfter3300ms:hoveredVisible,hiddenAfterMouseLeave:true},errors}
 await writeFile(out+'/timeouts.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result));assert.deepEqual(errors,[])
}finally{await browser.close()}
