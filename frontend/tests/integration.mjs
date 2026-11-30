// Navigation/auth-return contract fixtures only: not real backend or database acceptance.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
const base=process.env.UI_BASE_URL||'http://127.0.0.1:5182',out=process.env.UI_SCREENSHOT_DIR
let checks=0
try {
 const page=await browser.newPage(),errors=[],requests=[]
 page.setDefaultTimeout(7000)
 page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>requests.push(r.url()))
 await page.route(url=>url.pathname.startsWith('/api/'),r=>{
  const path=new URL(r.request().url()).pathname
  const data=path==='/api/auth/login'?{accessToken:'integration-contract-fixture'}:path==='/api/users/me'?{id:42,username:'integration-fixture',role:'LEARNER'}:null
  return r.fulfill({status:data?200:404,json:{success:!!data,data,message:'contract fixture'}})
 })
 for(const width of [1440,1024,390,320]) {
  await page.setViewportSize({width,height:900})
  for(const [path,section] of [['/',''],['/explore','Explore'],['/explore/stories/beijing','Explore'],['/living','Living'],['/compare','Compare'],['/login',''],['/register','']]) {
   await page.goto(base+path);await page.locator('h1').first().waitFor()
   assert.equal(await page.locator('.site-header').count(),1);assert.equal(await page.locator('.site-footer').count(),1)
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,`${width} ${path} overflow`)
   if(width<768){await page.getByRole('button',{name:'菜单',exact:true}).click();await page.locator('#site-menu.is-open').waitFor()}
   const nav=page.getByRole('navigation',{name:'主导航',exact:true});assert.equal(await nav.getByRole('link').count(),4)
   if(section)assert.equal(await nav.getByRole('link',{name:section,exact:true}).getAttribute('aria-current'),'page')
   if(width<768){await nav.getByRole('link').first().focus();await page.keyboard.press('Escape');assert.equal(await page.evaluate(()=>document.activeElement?.textContent),'菜单');assert.equal(await nav.isVisible(),false)}
   checks++
  }
 }
 await page.goto(base+'/login');await page.locator('.site-brand').first().click();await page.waitForURL(base+'/');checks++
 await page.getByRole('button',{name:'菜单',exact:true}).click();await page.getByRole('navigation',{name:'主导航',exact:true}).getByRole('link',{name:'Living',exact:true}).click();await page.waitForURL('**/living');assert.equal(await page.locator('#site-menu').isVisible(),false);checks++
 await page.goto(base+'/diagnosis?from=nav#question');await page.waitForURL('**/login?**');assert.equal(new URL(page.url()).searchParams.get('redirect'),'/diagnosis?from=nav#question');checks++
 for(const target of ['/living?category=space#directory','/explore/stories/suzhou','https://example.org','//example.org','/\\example.org','/%2f%2fexample.org','/%5cexample.org','/login','/register','/unknown','/%ZZ']) {
  await page.evaluate(()=>sessionStorage.clear());await page.goto(base+'/login?redirect='+encodeURIComponent(target))
  await page.locator('#username').fill('integration-fixture');await page.locator('#password').fill('fixture-password')
  await page.getByRole('button',{name:'登录，继续学习'}).click()
  const expected=['/living?category=space#directory','/explore/stories/suzhou'].includes(target)?target:'/dashboard'
  await page.waitForURL(base+expected);assert.ok(page.url().startsWith(base));checks++
 }
 await page.locator('.site-menu-toggle').click();await page.getByRole('button',{name:'退出登录',exact:true}).click();await page.waitForURL(base+'/');assert.equal(await page.evaluate(()=>sessionStorage.getItem('rentwise_access_token')),null);checks++
 // Registration detour retains only the validated internal return target.
 await page.goto(base+'/login?redirect=%2Fliving');await page.locator('.register-link a').click();await page.waitForURL('**/register?redirect=/living');await page.getByRole('link',{name:'返回登录'}).click();assert.equal(new URL(page.url()).searchParams.get('redirect'),'/living');checks++
 await page.evaluate(()=>sessionStorage.setItem('rentwise_access_token','integration-contract-fixture'))
 for(const path of ['/diagnosis','/training','/assessment','/results']){await page.goto(base+path);await page.locator('main').waitFor();assert.equal(await page.locator('.site-header').count(),0);checks++}
 // Expired identity retains the protected target and clears the shared session.
 await page.route('**/api/users/me',r=>r.fulfill({status:401,json:{success:false,message:'expired fixture'}}),{times:1})
 await page.goto(base+'/dashboard');await page.waitForURL('**/login?**');assert.equal(new URL(page.url()).searchParams.get('redirect'),'/dashboard');assert.equal(await page.evaluate(()=>sessionStorage.getItem('rentwise_access_token')),null);checks++
 await page.route('**/api/auth/login',r=>r.fulfill({status:401,json:{success:false,message:'invalid fixture'}}),{times:1})
 await page.locator('#username').fill('integration-fixture');await page.locator('#password').fill('wrong-fixture');await page.getByRole('button',{name:'登录，继续学习'}).click();await page.locator('.login-error').waitFor();assert.equal(new URL(page.url()).pathname,'/login');checks++
 await page.goto(base+'/living');await page.locator('.living-row a').first().click();await page.locator('.living-reading').waitFor();assert.equal(await page.locator('.site-header a[aria-current="page"]').textContent(),'Living');checks++
 await page.goto(base+'/');await page.locator('.site-skip').focus();await page.keyboard.press('Enter');assert.equal(await page.evaluate(()=>document.activeElement?.id),'public-content');checks++
 await page.evaluate(()=>sessionStorage.clear());await page.setViewportSize({width:1440,height:900});await page.goto(base+'/')
 assert.ok(!requests.some(u=>u.includes('webapi.amap.com')))
 for(const width of [1440,390]) {
  await page.setViewportSize({width,height:900});await page.goto(base+'/');for(const img of await page.locator('img').all()){await img.scrollIntoViewIfNeeded();await img.waitFor({state:'visible'});await img.evaluate(e=>e.decode())};await page.evaluate(()=>scrollTo(0,0))
  if(out){await mkdir(out,{recursive:true});await page.screenshot({path:`${out}/integration-home-${width}.png`,fullPage:true});if(width===390){await page.getByRole('button',{name:'菜单',exact:true}).click();await page.screenshot({path:`${out}/integration-menu-390.png`})}}
 }
 await page.emulateMedia({reducedMotion:'reduce'});assert.equal(await page.locator('.site-button').first().evaluate(e=>getComputedStyle(e).transitionDuration),'1e-05s');checks++
 assert.deepEqual(errors,[])
 console.log(`PASS ${checks} integration checks: public chrome, 4 widths, menu/focus, auth return fixtures, unsafe destinations, focused learning, no SDK, screenshots. No real login/DB claim.`)
} finally {await browser.close()}
