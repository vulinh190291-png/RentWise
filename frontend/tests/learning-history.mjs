import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge'})
const origin=process.env.FRONTEND_URL||'http://127.0.0.1:6192'
try {
 for(const width of [390,1440]){
 const page=await browser.newPage({viewport:{width,height:900}})
 await page.addInitScript(()=>sessionStorage.setItem('rentwise_access_token','browser-fixture-only'))
 const row={id:21,caseId:2,sessionId:null,source:'TRAINING',topic:'DEPOSIT_RETURN',difficulty:'EASY',correct:false,answeredAt:'2026-12-06T11:00:00'}
 const gets=[],errors=[];let fail=true,release
 page.on('pageerror',e=>errors.push(e.message))
 await page.route(url=>url.pathname.startsWith('/api/'),async route=>{
   const u=new URL(route.request().url())
   const out=(data,status=200)=>route.fulfill({status,json:{success:status===200,data,message:'fixture'}})
   if(u.pathname.endsWith('/users/me'))return out({id:1,username:'fixture',role:'LEARNER'})
   if(u.pathname.endsWith('/profile/me'))return out(null,404)
   if(!u.pathname.startsWith('/api/learning/history'))return out(null,404)
   assert.equal(route.request().method(),'GET');assert.equal(u.searchParams.has('userId'),false)
   gets.push(u.pathname+u.search)
   if(u.pathname.endsWith('/stats'))return out({total:11,correct:10,incorrect:1})
   if(u.pathname.endsWith('/21'))return out({record:row,selectedClarify:null,currentCase:{clauseText:'押金交接',question:'要确认什么？',explanation:'核对收据',followUpQuestion:'由谁签收？'}})
   if(fail){await new Promise(resolve=>release=resolve);fail=false;return out(null,503)}
   const items=u.searchParams.get('correct')==='true'?[]:[row]
   return out({page:+u.searchParams.get('page'),size:10,total:u.searchParams.has('correct')?items.length:11,items})
 })
 await page.goto(origin+'/dashboard')
 const history=page.locator('section.history')
 await history.getByRole('button',{name:'查看学习记录与错题'}).click()
 await history.getByText('正在读取学习记录…').waitFor()
 await page.waitForFunction(()=>document.querySelector('.history .summary')?.textContent?.includes('90.9%'))
 release();await history.getByRole('button',{name:'重试记录'}).click()
 await history.getByRole('button',{name:'下一页'}).focus()
 await page.keyboard.press('Enter')
 await history.getByRole('navigation',{name:'学习记录分页'}).getByText(/第 2 页/).waitFor()
 assert.equal(await page.evaluate(()=>document.activeElement?.textContent),'第 2 页答题记录')
 await page.keyboard.press('Tab')
 assert.equal(await page.evaluate(()=>document.activeElement?.textContent),'复习错题')
 await history.getByLabel('答题结果').selectOption('false')
 await history.getByRole('button',{name:'复习错题'}).click()
 await history.getByText(/当时的选择.*未留存/).waitFor()
 await history.getByText('核对收据',{exact:false}).waitFor()
 await history.getByLabel('知识主题').selectOption('DEPOSIT_RETURN')
 await history.getByLabel('学习类型').selectOption('TRAINING')
 await history.getByLabel('答题结果').selectOption('true')
 await history.getByText('没有符合条件的答题记录。').waitFor()
 assert.ok(gets.some(url=>url.includes('correct=true')&&url.includes('source=TRAINING')&&url.includes('topic=DEPOSIT_RETURN')&&url.includes('page=0')))
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
 assert.deepEqual(errors,[])
 await page.close()
 }
 console.log('PASS history browser fixtures at 390/1440: loading, retry, filters, paging, review, legacy null, empty')
} finally {await browser.close()}
