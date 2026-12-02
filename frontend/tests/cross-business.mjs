// Explicit content/auth fixtures; real read-only content checks are recorded separately.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {readFile,mkdir} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const data=JSON.parse(await readFile(new URL('../public/data/explore-cities.json',import.meta.url),'utf8')).cities
const browser=await chromium.launch({channel:'msedge',headless:true}),base=process.env.UI_BASE_URL||'http://127.0.0.1:5182',out=process.env.UI_SCREENSHOT_DIR
let checks=0
try{
 const page=await browser.newPage({viewport:{width:1440,height:900}}),errors=[],queries=[]
 page.setDefaultTimeout(7000);page.on('pageerror',e=>errors.push(e.message))
 let failure=false,empty=false,slow=false
 const codes=['geography','housing','cost','transport','employment','culture']
 await page.route(url=>url.pathname.startsWith('/api/'),async r=>{
  const url=new URL(r.request().url()),p=url.pathname
  if(p==='/api/content/cities')return r.fulfill({json:empty?[]:data.map(c=>({slug:c.id,name:c.name}))})
  if(p==='/api/content/compare'){
   queries.push([url.searchParams.get('left'),url.searchParams.get('right')]);if(slow)await new Promise(resolve=>setTimeout(resolve,350))
   if(failure)return r.fulfill({status:503,json:{}})
   return r.fulfill({json:{metrics:codes.map(code=>({code,name:code,kind:'TEXT',status:'MISSING',left:null,right:null}))}})
  }
  if(p==='/api/auth/login')return r.fulfill({json:{success:true,data:{accessToken:'cross-business-contract'}}})
  if(p==='/api/users/me')return r.fulfill({json:{success:true,data:{id:42,username:'fixture',role:'LEARNER'}}})
  return r.fulfill({status:404,json:{success:false,data:null,message:'Profile not initialized for user 42'}})
 })
 for(const slug of data.map(c=>c.id)){
  await page.goto(base+'/compare?left='+slug);await page.locator('.compare-section').last().waitFor();assert.equal(await page.getByLabel('城市一',{exact:true}).inputValue(),slug);assert.notEqual(await page.getByLabel('城市二',{exact:true}).inputValue(),slug);assert.ok(queries.at(-1).every(v=>data.some(c=>c.id===v)));checks++
 }
 for(const query of ['left=unknown','left=beijing&right=beijing','left=beijing&left=shanghai','right=//example.org','left=%3Cscript%3E']){
  await page.goto(base+'/compare?'+query);await page.locator('.compare-section').last().waitFor();await page.getByText('城市参数无效或重复，已恢复为可用的不同城市组合。',{exact:true}).waitFor();assert.ok(queries.at(-1).every(v=>data.some(c=>c.id===v)));assert.notEqual(...queries.at(-1));checks++
 }
 await page.goto(base+'/explore?city=suzhou');await page.getByRole('heading',{name:'苏州',exact:true}).waitFor();await page.getByRole('link',{name:'将 苏州 放入城市比较 ↗',exact:true}).click();await page.locator('.compare-section').last().waitFor();assert.equal(await page.getByLabel('城市一',{exact:true}).inputValue(),'suzhou');await page.getByRole('link',{name:'返回 苏州 城市档案 ↗',exact:true}).click();await page.getByRole('heading',{name:'苏州',exact:true}).waitFor();checks++
 await page.goto(base+'/explore/stories/shanghai');const related=page.locator('.related-reading');await related.getByRole('link',{name:'把上海放入城市比较',exact:false}).click();await page.locator('.compare-section').last().waitFor();assert.equal(await page.getByLabel('城市一',{exact:true}).inputValue(),'shanghai');await page.getByRole('link',{name:'阅读 上海 住宅故事 ↗',exact:true}).click();await page.locator('.story').waitFor();checks++
 await page.locator('.related-reading').getByRole('link',{name:'给日常，留一条从容的动线。',exact:false}).click();await page.locator('.living-reading').waitFor();await page.locator('.related-reading').getByRole('link',{name:'门里门外，里弄里的城市生活',exact:false}).click();await page.waitForURL('**/explore/stories/shanghai');checks++
 await page.goto(base+'/living/objects-that-stay');assert.equal(await page.locator('.related-reading').count(),0);checks++
 await page.goto(base+'/explore?city=unknown&city=beijing');await page.getByText('城市参数无效，请从现有目录选择。',{exact:true}).waitFor();assert.equal(await page.locator('.city-choice').count(),8);checks++
 // Browser back waits for async layout before restoring the previous reading position.
 await page.goto(base+'/living/a-moment-outside');await page.locator('.related-reading').scrollIntoViewIfNeeded();await page.waitForTimeout(400);const link=page.locator('.related-reading a').first();await link.scrollIntoViewIfNeeded();const y=await page.evaluate(()=>scrollY);await link.click();await page.locator('.story').waitFor();await page.goBack();await page.waitForFunction(y=>Math.abs(scrollY-y)<60,y);checks++
 for(const width of [1440,1024,390,320]){
  await page.setViewportSize({width,height:900});await page.goto(base+'/explore?city=beijing');await page.getByRole('heading',{name:'北京',exact:true}).waitFor();assert.equal(await page.locator('.city-detail').isVisible(),true);assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);checks++
  await page.goto(base+'/compare?left=shanghai&right=suzhou');await page.locator('.compare-section').last().waitFor();assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);checks++
 }
 await page.setViewportSize({width:390,height:900});await page.goto(base+'/explore');await page.locator('.city-choice').last().waitFor();await page.getByLabel('搜索城市、拼音或住宅特点').fill('北京');await page.locator('.city-choice').first().click();assert.equal(await page.getByLabel('搜索城市、拼音或住宅特点').inputValue(),'北京');await page.getByRole('link',{name:'将 北京 放入城市比较 ↗',exact:true}).click();await page.locator('.compare-section').last().waitFor();await page.getByLabel('城市一',{exact:true}).selectOption('suzhou');await page.getByRole('button',{name:'查看生活图鉴',exact:true}).click();await page.locator('.compare-section').last().waitFor();await page.getByRole('link',{name:'返回 苏州 城市档案 ↗',exact:true}).click();await page.getByRole('heading',{name:'苏州',exact:true}).waitFor();assert.equal(await page.locator('.city-detail').isVisible(),true);checks++
 await page.goto(base+'/compare?left=guangzhou&right=harbin');await page.locator('.compare-section').last().waitFor();assert.equal(await page.locator('.city-return a').count(),4);assert.equal(await page.locator('.city-return a[href="/explore/stories/harbin"]').count(),1);assert.equal(await page.locator('.city-return a[href="/explore/stories/guangzhou"]').count(),1);assert.equal(await page.locator('.number').count(),0);checks++
 slow=true;await page.locator('.related-reading').scrollIntoViewIfNeeded();const compareY=await page.evaluate(()=>scrollY);await page.locator('.related-reading a').first().evaluate(el=>el.addEventListener('click',()=>{window.__compareLeaveY=scrollY},{capture:true,once:true}));await page.locator('.related-reading a').first().click();await page.waitForURL('**/login?**');const leaveY=await page.evaluate(()=>window.__compareLeaveY);assert.equal(typeof leaveY,'number');await page.goBack();await page.locator('.compare-section').last().waitFor();await page.waitForFunction(y=>Math.abs(scrollY-y)<60,leaveY).catch(async error=>{console.error('scroll restoration',{beforeClick:compareY,atNavigation:leaveY,restored:await page.evaluate(()=>scrollY)});throw error});slow=false;checks++
 failure=true;await page.getByRole('button',{name:'查看生活图鉴',exact:true}).click();await page.getByRole('alert').waitFor();assert.equal(await page.locator('.city-return a').count(),4);assert.equal(await page.locator('.city-return a[href="/explore/stories/harbin"]').count(),1);assert.equal(await page.locator('.city-return a[href="/explore/stories/guangzhou"]').count(),1);failure=false;await page.getByRole('button',{name:'重试',exact:true}).click();await page.locator('.compare-section').last().waitFor();checks++
 empty=true;await page.goto(base+'/compare');await page.getByText('可用城市不足两座，暂时无法比较。',{exact:true}).waitFor();assert.equal(await page.getByRole('button',{name:'查看生活图鉴'}).isDisabled(),true);empty=false;checks++
 await page.goto(base+'/living/room-for-everyday');await page.locator('.related-reading').getByRole('link',{name:'把观察带进租约阅读',exact:false}).click();await page.waitForURL('**/login?**');assert.equal(new URL(page.url()).searchParams.get('redirect'),'/dashboard');await page.locator('#username').fill('fixture');await page.locator('#password').fill('fixture-password');await page.getByRole('button',{name:'登录，继续学习'}).click();await page.waitForURL('**/dashboard');await page.locator('.related-feature').waitFor();assert.equal(await page.locator('.related-feature h3 a').count(),3);checks++
 await page.emulateMedia({reducedMotion:'reduce'});assert.equal(await page.locator('.related-feature').evaluate(el=>getComputedStyle(el).transform),'none');checks++
 // Pointer at (195,24) after mobile login can hover the toast and pause its timer.
 // Hover behavior is independently covered by integration-timeouts.mjs; keep this deadline unchanged.
 await page.mouse.move(0,899)
 await page.locator('.el-message').waitFor({state:'hidden'})
 if(out){await mkdir(out,{recursive:true});for(const width of [1440,390]){await page.setViewportSize({width,height:900});await page.locator('.related-feature').scrollIntoViewIfNeeded();await page.locator('.related-feature img').waitFor({state:'visible'});await page.locator('.related-feature img').evaluate(el=>el.decode());await page.screenshot({path:`${out}/dashboard-related-fixture-${width}.png`,fullPage:true})}}
 assert.deepEqual(errors,[]);console.log(`PASS ${checks} cross-business UI checks (content/auth fixtures, no DB writes)`)
}finally{await browser.close()}
