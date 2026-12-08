// Release review, browser navigation with in-memory HTTP fixtures. No production writes.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir} from 'node:fs/promises'
import {join} from 'node:path'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const origin=process.env.FRONTEND_URL||'http://127.0.0.1:6202'
assert.ok(['localhost','127.0.0.1'].includes(new URL(origin).hostname))
const browser=await chromium.launch({channel:'msedge'})
const topics=['DEPOSIT_RETURN','EARLY_TERMINATION','REPAIR_RESPONSIBILITY','COST_BEARING','BREACH_LIABILITY']
const names=['押金返还','提前退租','维修责任','费用承担','违约责任']
const cases=Array.from({length:10},(_,i)=>({caseId:i+1,topic:topics[i%5],difficulty:'EASY',
 clauseText:'评审样例：搬离前核对交接清单和款项凭据。',question:'还需要进一步核对吗？'}))
const profile={userId:1,topics:topics.map((topic,i)=>({topic,topicName:names[i],masteryScore:60,level:'NORMAL',consecutiveWrong:0,lastDifficulty:'EASY'}))}
const next={userId:1,topic:topics[0],difficulty:'EASY',reason:'根据本次学习记录继续练习。',learningCard:null,trainingCase:cases[0]}
const complete=sessionId=>({userId:1,sessionId,syncStatus:'SYNCED',profile,plan:{focusTopic:topics[0]},nextTraining:next})
const out=process.env.UI_SCREENSHOT_DIR
async function capture(page,name){if(!out)return;await mkdir(out,{recursive:true});await page.evaluate(()=>document.fonts.ready);await page.locator('.el-message').first().waitFor({state:'hidden'});await page.screenshot({path:join(out,name+'.png')})}
try{
const page=await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'})
page.setDefaultTimeout(7000)
const errors=[],facts=[]
let registered=false,logged=false,diagnosed=false,pending=true
page.on('pageerror',e=>errors.push(e.message))
function record(source,c,correct,selectedClarify,sessionId=null){
 const row={id:facts.length+1,caseId:c.caseId,source,topic:c.topic,difficulty:c.difficulty,correct,answeredAt:'2026-12-07T06:26:00Z',sessionId,selectedClarify}
 facts.push(row);return row
}
await page.route(url=>url.pathname.startsWith('/api/'),async r=>{
 const url=new URL(r.request().url()),p=url.pathname
 const answer=(data,status=200)=>r.fulfill({status,json:{success:status===200,message:'fixture',data}})
 if(p==='/api/auth/register'){registered=true;return answer({id:1,username:'review_guest',role:'LEARNER'})}
 if(p==='/api/auth/login'){assert.ok(registered);logged=true;return answer({accessToken:'browser-fixture',tokenType:'Bearer',expiresIn:3600})}
 assert.equal(r.request().headers().authorization,'Bearer browser-fixture');assert.ok(logged)
 if(p==='/api/users/me')return answer({id:1,username:'review_guest',role:'LEARNER'})
 if(p==='/api/profile/me')return diagnosed?answer(profile):answer(null,404)
 if(p==='/api/training/next')return answer(next)
 if(p==='/api/diagnosis/start')return answer({userId:1,sessionId:1,cases})
 if(p==='/api/diagnosis/1/answers'){const {caseId,selectedClarify}=r.request().postDataJSON();const row=record('DIAGNOSIS',cases[caseId-1],caseId!==1,selectedClarify,1);return answer({answerId:row.id,...row})}
 if(p==='/api/diagnosis/1/finish'){diagnosed=true;return answer(complete(1))}
 if(p==='/api/training/answers'){const row=record('TRAINING',cases[0],false,true);return answer({answer:{answerId:row.id,...row},feedback:{correct:false,explanation:'请先核对交接记录。',suggestedQuestion:'由谁签收？'},syncStatus:'SYNCED',updatedMastery:profile.topics[0],nextTraining:next})}
 if(p==='/api/assessment/start')return answer({userId:1,sessionId:2,cases:cases.slice(0,5)})
 if(p==='/api/assessment/2/finish'){
   if(pending){pending=false;for(const {caseId,selectedClarify} of r.request().postDataJSON().answers)record('ASSESSMENT',cases[caseId-1],true,selectedClarify,2);return answer({factsCommitted:true,syncStatus:'PENDING',recoveryAction:'REPLAY_SAME_REQUEST_OR_RECOVER_OUTBOX'},503)}
   assert.equal(facts.length,16)
   return answer(complete(2))
 }
 if(p==='/api/learning/history/stats')return answer({total:facts.length,correct:14,incorrect:2})
 if(p==='/api/learning/history'){const list=facts.toReversed().filter(f=>url.searchParams.get('correct')!=='false'||!f.correct);return answer({page:0,size:10,total:list.length,items:list.slice(0,10)})}
 if(p.match(/^\/api\/learning\/history\/\d+$/)){const row=facts.find(f=>f.id===Number(p.split('/').at(-1)));return answer({record:row,selectedClarify:row.selectedClarify,currentCase:{...cases[0],explanation:'请先核对交接记录。',followUpQuestion:'由谁签收？'}})}
 throw Error('Unexpected fixture request '+p)
})
const btn=s=>page.getByRole('button',{name:s,exact:true}),go=s=>btn(s).click()
await page.goto(origin+'/dashboard');await page.waitForURL(url=>url.pathname==='/login'&&url.searchParams.get('redirect')==='/dashboard')
await page.getByRole('link',{name:'创建账户',exact:true}).click();await page.waitForURL(url=>url.pathname==='/register')
await page.setViewportSize({width:320,height:568})
for(const [label,hint] of [['用户名','用户名长度为 3～32 位'],['密码','密码长度为 8～64 位']]){
 const input=page.getByLabel(label,{exact:true})
 assert.equal(await input.evaluate(el=>document.getElementById(el.getAttribute('aria-describedby'))?.textContent),hint)
 const bounds=await page.getByText(hint,{exact:true}).boundingBox()
 assert.ok(bounds && bounds.x>=0 && bounds.x+bounds.width<=320)
}
assert.ok((await page.getByRole('link',{name:'返回登录'}).boundingBox()).height>=44)
await page.setViewportSize({width:1440,height:900})
for(const [label,value] of [['用户名','review_guest'],['密码','fixture-example'],['确认密码','fixture-example']])await page.getByLabel(label,{exact:true}).fill(value)
await page.locator('button[type=submit]').click();await page.waitForURL(url=>url.pathname==='/login'&&url.searchParams.get('redirect')==='/dashboard')
await page.locator('#username').fill('review_guest');await page.locator('#password').fill('fixture-example');await page.keyboard.press('Enter')
await page.waitForURL('**/dashboard');await go('前往学习诊断');await page.waitForURL('**/diagnosis');await go('开始学习诊断')
for(let i=0;i<10;i++){
 const yes=btn('需要进一步澄清');await yes.focus();await page.keyboard.press('Space');assert.equal(await yes.getAttribute('aria-pressed'),'true')
 if(i===0)await capture(page,'learning-diagnosis-1440')
 await go('提交答案');await go(i===9?'完成诊断':'下一题')
}
await go('查看学习画像');await page.waitForURL('**/results');await go('开始推荐训练');await page.waitForURL('**/training');await go('需要进一步澄清');await go('提交答案')
await page.getByText('请先核对交接记录。',{exact:true}).waitFor()
assert.match(await page.locator('.follow-up').innerText(),/建议核对事项/)
await page.getByRole('link',{name:'返回个人空间 ↗'}).click()
await page.setViewportSize({width:390,height:844})
await go('开始阶段测评');await go('开始五题测评')
for(let i=0;i<5;i++){await go('需要进一步澄清');await go(i<4?'下一题':'提交全部答案')}
await page.getByText('答案已保存，结果正在同步。',{exact:true}).waitFor();await btn('再次确认结果').scrollIntoViewIfNeeded()
await capture(page,'learning-pending-390');await go('再次确认结果');await go('查看学习画像')
await page.getByRole('link',{name:'返回个人空间 ↗'}).click()
await go('查看学习记录与错题');await page.getByLabel('答题结果').selectOption('false')
await btn('复习错题').first().click();const title=page.getByRole('heading',{name:'我的学习历史'})
await title.evaluate(e=>e.scrollIntoView({block:'start'}));await page.getByText('当前题库参考',{exact:true}).waitFor()
assert.equal(await page.evaluate(()=>innerWidth>=document.documentElement.scrollWidth),true);await capture(page,'learning-history-390')
assert.equal(facts.length,16);assert.deepEqual(errors,[])
console.log('PASS fixture journey: protected entry/register/login, diagnosis → profile → training → assessment Pending/replay → dashboard/history/wrong answer. 1440/390 simulated, Edge',browser.version())
}finally{await browser.close()}
