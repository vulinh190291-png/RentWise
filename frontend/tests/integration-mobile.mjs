// Integration v0.4-B: explicit HTTP fixtures; no real account, database or map requests.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir,writeFile} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const base=process.env.UI_BASE_URL||'http://127.0.0.1:5186',out=process.env.UI_SCREENSHOT_DIR
assert.ok(out,'Persistent UI_SCREENSHOT_DIR required')
await mkdir(out,{recursive:true})
const browser=await chromium.launch({channel:'msedge',headless:true}),page=await browser.newPage({viewport:{width:320,height:844}})
page.setDefaultTimeout(8000)
const errors=[],results=[];let failure=false,delay=0,empty=false,requests=0
page.on('pageerror',e=>errors.push(e.message))
const codes=['geography','housing','cost','transport','employment','culture'],names=['地理环境','住房建筑','居住成本','交通通勤','就业发展','文化生活']
await page.route(url=>url.pathname.startsWith('/api/'),async r=>{
 const p=new URL(r.request().url()).pathname
 if(p==='/api/content/cities')return r.fulfill({json:[{slug:'beijing',name:'北京'},{slug:'shanghai',name:'上海'},{slug:'suzhou',name:'苏州'}]})
 if(p==='/api/content/compare'){requests++;if(delay)await new Promise(resolve=>setTimeout(resolve,delay));return r.fulfill({status:failure?503:200,json:failure?{}:{metrics:empty?[]:codes.map((code,i)=>({code,name:names[i],kind:'TEXT',status:'MISSING',left:null,right:null}))}})}
 return r.fulfill({status:503,json:{success:false,data:null,message:'Mobile UI fixture; no backend request'}})
})
async function check(name,fn){try{await fn();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:e.message.split('\n')[0]})}}
async function capture(name){
 await page.evaluate(async()=>{for(let y=0;y<document.documentElement.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,80))}scrollTo(0,0);document.querySelector('.dimensions')?.scrollTo(0,0)})
 await page.evaluate(()=>Promise.all([...document.images].map(img=>img.decode().catch(()=>{}))))
 await page.waitForTimeout(650)
 await page.screenshot({path:out+'/'+name+'.png',fullPage:true})
}
try{
 for(const width of [320,390]){
  await page.setViewportSize({width,height:844});await page.goto(base+'/compare');await page.locator('.compare-section').last().waitFor()
  await check('compact dimension navigation '+width,async()=>assert.ok((await page.locator('.dimensions').boundingBox()).height<=85))
  await check('paired selectors '+width,async()=>{const a=await page.getByLabel('城市一',{exact:true}).boundingBox(),b=await page.getByLabel('城市二',{exact:true}).boundingBox();assert.ok(Math.abs(a.y-b.y)<2);assert.ok(a.width>100&&b.width>100)})
  await check('same metric contains both cities '+width,async()=>{for(const section of await page.locator('.compare-section').all())assert.deepEqual(await section.locator('.pair h3').allTextContents(),['北京','上海'])})
  await check('dimension keyboard destination '+width,async()=>{const a=page.getByRole('link',{name:'文化生活',exact:true});await a.focus();await page.keyboard.press('Enter');await page.waitForFunction(()=>document.activeElement===document.querySelector('#culture h2'));assert.ok((await page.locator('#culture h2').boundingBox()).y>=0)})
  await page.evaluate(()=>scrollTo(0,0));await capture('compare-fixture-'+width)
  await check('no horizontal page overflow '+width,async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false))
  await page.goto(base+'/login');await page.locator('#username').waitFor()
  await check('mobile form text 16px '+width,async()=>assert.ok(await page.locator('#username').evaluate(el=>parseFloat(getComputedStyle(el).fontSize)>=16)))
  await check('form contrast '+width,async()=>{
   const ratio=await page.locator('.rw-auth').evaluate(el=>{
    const css=getComputedStyle(el),lum=hex=>{const values=hex.trim().slice(1).match(/../g).map(v=>parseInt(v,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return values[0]*.2126+values[1]*.7152+values[2]*.0722}
    return ['--el-color-danger','--el-text-color-placeholder'].map(k=>1.05/(lum(css.getPropertyValue(k))+.05))
   });assert.ok(ratio.every(v=>v>=4.5))
  })
  await capture('login-'+width)
 }
 await page.goto(base+'/');await page.getByRole('button',{name:'菜单',exact:true}).click();await page.keyboard.press('Shift+Tab')
 await check('menu closes when focus leaves toggle backwards',async()=>assert.equal(await page.locator('#site-menu').isVisible(),false))
 await page.locator('.site-menu-toggle').focus();await page.keyboard.press('Escape');await page.getByRole('button',{name:'菜单',exact:true}).click();await page.getByRole('navigation',{name:'主导航',exact:true}).getByRole('link').first().focus();await page.keyboard.press('Escape')
 await check('Escape restores menu toggle',async()=>assert.equal(await page.evaluate(()=>document.activeElement?.textContent),'菜单'))
 await page.getByRole('button',{name:'菜单',exact:true}).click();await page.setViewportSize({width:1024,height:900});await page.setViewportSize({width:390,height:844})
 await check('responsive menu clears stale open state',async()=>assert.equal(await page.locator('#site-menu').isVisible(),false))
 await page.setViewportSize({width:1024,height:900});await page.getByRole('navigation',{name:'主导航',exact:true}).getByRole('link').first().focus();await page.setViewportSize({width:390,height:844})
 await check('desktop to mobile focus remains visible',async()=>await page.waitForFunction(()=>document.activeElement===document.querySelector('.site-menu-toggle')))
 await page.locator('.site-menu-toggle').focus();await page.setViewportSize({width:1024,height:900})
 await check('mobile to desktop focus remains visible',async()=>await page.waitForFunction(()=>document.activeElement===document.querySelector('#site-menu a')))
 await page.setViewportSize({width:390,height:844})
 await page.goto(base+'/compare');await page.locator('.compare-section').last().waitFor();failure=true;await page.getByRole('button',{name:'查看生活图鉴',exact:true}).click();await page.getByRole('alert').waitFor()
 await check('failure has only one unambiguous state',async()=>assert.equal(await page.getByText('暂时没有指标资料。',{exact:true}).count(),0))
 await page.getByRole('button',{name:'重试',exact:true}).click();await page.getByRole('alert').waitFor()
 await check('retry failure focus',async()=>await page.waitForFunction(()=>document.activeElement?.getAttribute('role')==='alert'))
 await capture('compare-error-390')
 failure=false;delay=350;await page.getByRole('button',{name:'重试',exact:true}).click();await page.locator('.compare-section').last().waitFor()
 await check('retry restores result focus',async()=>{await page.waitForFunction(()=>document.activeElement===document.querySelector('.compare-section h2'))})
 // A delayed retry must not steal focus after the user chooses another control.
 failure=true;await page.getByRole('button',{name:'查看生活图鉴',exact:true}).click();await page.getByRole('alert').waitFor();failure=false
 await page.getByRole('button',{name:'重试',exact:true}).click();await page.getByLabel('城市一',{exact:true}).focus();await page.locator('.compare-section').last().waitFor()
 await check('retry respects moved focus',async()=>assert.equal(await page.getByLabel('城市一',{exact:true}).evaluate(el=>el===document.activeElement),true))
 await check('pending selection has no contradictory empty message',async()=>{await page.getByLabel('城市二',{exact:true}).selectOption('suzhou');assert.equal(await page.getByText('暂时没有指标资料。',{exact:true}).count(),0)})
 const before=requests;await page.getByRole('button',{name:'查看生活图鉴',exact:true}).click()
 await check('submit disabled while pending',async()=>assert.equal(await page.getByRole('button',{name:'读取中…',exact:true}).isDisabled(),true))
 await page.locator('.compare-section').last().waitFor();assert.equal(requests,before+1)
 empty=true;await page.getByRole('button',{name:'查看生活图鉴',exact:true}).click();await page.getByText('暂时没有指标资料。',{exact:true}).waitFor()
 await check('empty response announced',async()=>assert.equal(await page.getByText('暂时没有指标资料。',{exact:true}).getAttribute('role'),'status'))
 failure=true;await page.getByRole('button',{name:'查看生活图鉴',exact:true}).click();await page.getByRole('alert').waitFor();failure=false
 await page.getByRole('button',{name:'重试',exact:true}).click();await page.getByText('暂时没有指标资料。',{exact:true}).waitFor()
 await check('retry empty focus',async()=>await page.waitForFunction(()=>document.activeElement?.classList.contains('compare-state')&&document.activeElement?.getAttribute('role')==='status'))
 await capture('compare-empty-390')
 await page.goto(base+'/register');await page.locator('.register-card input').first().waitFor()
 await check('registration input readability',async()=>assert.ok((await page.locator('.register-card input').evaluateAll(els=>els.map(el=>parseFloat(getComputedStyle(el).fontSize)))).every(size=>size>=16)))
 await page.goto(base+'/living');await page.getByRole('button',{name:'居住好物',exact:true}).click();await page.waitForFunction(()=>document.querySelectorAll('.living-row').length===2)
 await check('filter keeps keyboard focus and selection',async()=>{assert.equal(await page.getByRole('button',{name:'居住好物',exact:true}).getAttribute('aria-pressed'),'true');assert.equal(await page.evaluate(()=>document.activeElement?.textContent),'居住好物')})
 await capture('living-filter-390')
 await page.goto(base+'/explore');await page.locator('.city-choice').last().waitFor();await page.getByLabel('搜索城市、拼音或住宅特点').fill('上海');await page.locator('.city-choice').click();await page.getByRole('button',{name:'返回城市列表',exact:true}).click()
 await check('city detail restores selection focus',async()=>assert.equal(await page.locator('.city-choice').evaluate(el=>el===document.activeElement),true))
 await page.getByLabel('搜索城市、拼音或住宅特点').fill('no-such-city');await capture('explore-empty-390')
 assert.deepEqual(errors,[])
 await writeFile(out+'/results.json',JSON.stringify({browser:await browser.version(),simulatedViewports:true,fixtures:true,results,errors},null,2))
 console.log(JSON.stringify(results));assert.ok(results.every(r=>r.pass),'Mobile interaction checks failed')
}finally{await browser.close()}
