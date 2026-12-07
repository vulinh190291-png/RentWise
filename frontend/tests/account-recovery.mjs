// Browser fixtures only. No real credentials and no backend writes.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir} from 'node:fs/promises'
import {join} from 'node:path'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const base=process.env.FRONTEND_URL||'http://127.0.0.1:6202'
const browser=await chromium.launch({channel:'msedge'})
try{
 for(const width of [390,1440]){
  const page=await browser.newPage({viewport:{width,height:width===390?844:900},reducedMotion:'reduce'})
  page.setDefaultTimeout(5000)
  await page.addInitScript(()=>{if(!sessionStorage.getItem('seeded')){
    sessionStorage.setItem('seeded','1');sessionStorage.setItem('rentwise_access_token','synthetic-fixture')
  }})
  let status=503,me=0,profile=0
  await page.route(u=>u.pathname.startsWith('/api/'),r=>{
    const path=new URL(r.request().url()).pathname
    if(path==='/api/users/me'){
      me++;return r.fulfill({status,json:{success:status===200,message:'fixture',data:status===200?{id:1,username:'评审样例',role:'LEARNER'}:null}})
    }
    assert.equal(path,'/api/profile/me');profile++;return r.fulfill({status:404,json:{success:false,data:null,message:'Profile not initialized for user 1'}})
  })
  await page.goto(base+'/dashboard')
  const retry=page.getByRole('button',{name:'重试读取账号'})
  await retry.waitFor()
  assert.equal(await page.evaluate(()=>sessionStorage.getItem('rentwise_access_token')),'synthetic-fixture')
  assert.equal(profile,0)
  assert.equal(await page.getByRole('heading',{name:'我的学习历史'}).count(),0)
  const out=process.env.UI_SCREENSHOT_DIR
  if(out&&width===390){await mkdir(out,{recursive:true});await page.screenshot({path:join(out,'learning-account-503-after-390.png')})}
  status=200;await retry.focus();await page.keyboard.press('Enter')
  await page.getByRole('heading',{name:'尚无学习画像'}).waitFor()
  assert.equal(me,2);assert.equal(profile,1)
  assert.equal(await page.evaluate(()=>document.activeElement?.tagName),'H1')
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
  status=401;await page.reload();await page.waitForURL('**/login?redirect=*')
  assert.equal(new URL(page.url()).searchParams.get('redirect'),'/dashboard')
  assert.equal(await page.evaluate(()=>sessionStorage.getItem('rentwise_access_token')),null)
  await page.close()
 }
 console.log('PASS account recovery fixtures: temporary 503, keyboard retry, profile loaded once, 401/login return, 390/1440')
}finally{await browser.close()}
