// Explicit HTTP fixtures for UI edge states, not real backend acceptance.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
const base=process.env.FRONTEND_URL||'http://127.0.0.1:5182'
const topics=['DEPOSIT_RETURN','EARLY_TERMINATION','REPAIR_RESPONSIBILITY','COST_BEARING','BREACH_LIABILITY']
const cases=topics.flatMap((topic,i)=>[0,1].map(n=>({caseId:i*2+n+1,topic,difficulty:'EASY',clauseText:'UI契约测试条款，不是现实租约。',question:'是否需要进一步澄清？'})))
const profile={userId:42,topics:topics.map(topic=>({topic,topicName:topic,masteryScore:60,level:'NORMAL',consecutiveWrong:0,lastDifficulty:'EASY'}))}
const next={userId:42,topic:topics[0],difficulty:'EASY',reason:'UI fixture recommendation',learningCard:null,trainingCase:cases[0]}
let checks=0
try{
 const page=await browser.newPage({viewport:{width:390,height:844}}),errors=[]
 page.on('pageerror',e=>errors.push(e.message));page.setDefaultTimeout(6000)
 await page.addInitScript(()=>sessionStorage.setItem('rentwise_access_token','learning-ui-fixture'))
 let mode='empty',answerCalls=0,release
 const profileGate = Promise.withResolvers()
 await page.route(url=>url.pathname.startsWith('/api/'),async r=>{
  const p=new URL(r.request().url()).pathname
  const reply=(status,data,message='fixture')=>r.fulfill({status,json:{success:status===200,data,message}})
  if(p==='/api/users/me')return reply(200,{id:42,username:'fixture',role:'LEARNER'})
  if(p==='/api/profile/me'){
   if(mode==='loading')await profileGate.promise
   return reply(200,mode==='empty'?{userId:42,topics:[]}:profile)
  }
  if(p==='/api/training/next')return reply(200,next)
  if(p==='/api/diagnosis/start')return reply(200,{userId:42,sessionId:1,cases})
  if(p==='/api/diagnosis/1/answers'){
   answerCalls++;await new Promise(resolve=>release=resolve)
   return reply(200,{answerId:1,caseId:1,topic:topics[0],difficulty:'EASY',correct:true})
  }
  if(p==='/api/training/answers'){
   answerCalls++
   if(mode==='uncertain')return r.abort('connectionrefused')
   return reply(200,{answer:{answerId:2,caseId:1,topic:topics[0],difficulty:'EASY',correct:true},feedback:{correct:true,explanation:'UI反馈夹具',suggestedQuestion:''},updatedMastery:null,nextTraining:null,syncStatus:'PENDING'})
  }
  return reply(503,null,'fixture service unavailable')
 })
 for(const route of ['dashboard','results']){await page.goto(base+'/'+route);await page.getByRole('heading',{name:'暂无主题数据',exact:true}).waitFor();assert.equal(await page.locator('.el-progress').count(),0);checks++}
 // The skeleton renders before /users/me settles. Wait for the profile request itself.
 mode='loading';const profileStarted=page.waitForRequest(r=>r.url().endsWith('/api/profile/me'))
 await page.goto(base+'/dashboard');await profileStarted;await page.locator('.el-skeleton').first().waitFor();checks++
 mode='profile';profileGate.resolve();await page.locator('.topic-row').first().waitFor()
 await page.goto(base+'/diagnosis');await page.getByRole('button',{name:'开始学习诊断',exact:true}).click();const yes=page.getByRole('button',{name:'需要进一步澄清',exact:true});await yes.focus();await page.keyboard.press('Enter');assert.equal(await yes.getAttribute('aria-pressed'),'true');checks++
 await page.getByRole('button',{name:'提交答案',exact:true}).click();await page.waitForTimeout(100);assert.equal(await yes.isDisabled(),true);assert.equal(answerCalls,1);release();await page.getByText('回答正确',{exact:true}).waitFor();assert.equal(await page.locator('.el-progress').getAttribute('aria-valuenow'),'10');checks++
 assert.equal(await page.locator('.el-progress-bar__inner').evaluate(e=>getComputedStyle(e).transitionDuration),'0.45s');checks++
 await page.emulateMedia({reducedMotion:'reduce'});assert.equal(await page.locator('.learning-enter').evaluate(e=>getComputedStyle(e).animationName),'none');assert.equal(await page.locator('.el-progress-bar__inner').evaluate(e=>getComputedStyle(e).transitionDuration),'0s');checks++
 mode='uncertain';await page.goto(base+'/training');await page.getByRole('button',{name:'需要进一步澄清',exact:true}).click();await page.getByRole('button',{name:'提交答案',exact:true}).click();await page.getByText('提交结果尚未确认，可使用原请求编号安全重试。',{exact:true}).first().waitFor();assert.equal(await page.getByRole('button',{name:'需要进一步澄清',exact:true}).isDisabled(),true);checks++
 mode='pending';const retry=page.getByRole('button',{name:/重试/}).first();await retry.click();await page.getByText('答案已保存，学习画像正在同步',{exact:true}).waitFor();checks++
 await page.getByRole('link',{name:'返回个人空间 ↗',exact:true}).click();await page.locator('.receipt-list li').waitFor();assert.ok((await page.locator('.receipt-list').innerText()).includes('画像待同步'));assert.equal(await page.locator('.receipt-list li').count(),1);checks++
 await page.getByRole('button',{name:'菜单',exact:true}).click();await page.getByRole('button',{name:'退出登录',exact:true}).click();await page.waitForURL(base+'/');await page.evaluate(()=>sessionStorage.setItem('rentwise_access_token','different-user-fixture'));await page.goto(base+'/dashboard');await page.locator('.receipt-empty').waitFor();checks++
 assert.deepEqual(errors,[]);console.log(`PASS ${checks} learning UI edge checks (fixtures): empty/loading, keyboard selection, submit lock, actual progress binding, reduced motion, uncertain/PENDING, receipts/logout isolation`)
}finally{await browser.close()}
