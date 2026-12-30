// Read-only checks against local Content/Gateway. No browser routes or HTTP fixtures.
import assert from 'node:assert/strict'
import {mkdir, readFile, writeFile} from 'node:fs/promises'
import {createRequire} from 'node:module'

const endpoints=(process.env.COMPARE_API_BASES||'http://127.0.0.1:8084').split(',').map(s=>s.trim())
const site=process.env.UI_BASE_URL||'http://127.0.0.1:5182'
const out=process.env.UI_SCREENSHOT_DIR
for(const origin of [...endpoints,site]){
  const url=new URL(origin)
  assert(['127.0.0.1','localhost','[::1]'].includes(url.hostname)&&url.origin===origin, 'Local origin without credentials/path required')
}
if(out)await mkdir(out,{recursive:true})
const slugs=['beijing','shanghai','guangzhou','suzhou','xiamen','lijiang','huangshan','harbin']
const dimensions=['geography','housing','cost','transport','employment','culture']
const indicators={cost:'全体居民人均消费支出',employment:'全体居民人均可支配收入'}
const stocks=new Map(slugs.map(slug=>[slug,{}]))
const sql=async name=>readFile(new URL('../../sql/'+name,import.meta.url),'utf8')

// Parse the reviewed literal tuples only. Reject unmatched rows or syntax instead of
// accepting a partial expectation that would turn a missing import into a passing test.
const stringLit="'((?:[^']|'')*)'"
function tuples(script,table,fields){
  const start=new RegExp('INSERT\\s+INTO\\s+'+table+'\\s+VALUES\\s*','i').exec(script)
  assert(start,'Missing seed rows for '+table)
  const rows=[],re=new RegExp('\\(\\s*'+fields.map(f=>f==='s'?stringLit:'(\\d+)').join('\\s*,\\s*')+'\\s*\\)\\s*([,;])\\s*','y')
  re.lastIndex=start.index+start[0].length
  while(true){
    const row=re.exec(script)
    assert(row,'Unrecognized seed row in '+table+' after '+rows.length+' rows')
    rows.push(row.slice(1,-1).map((v,i)=>fields[i]==='s'?v.replaceAll("''","'"):Number(v)))
    if(row.at(-1)===';')return rows
  }
}
function record(slug,code,amount,title,url,checkedAt){
  assert(stocks.has(slug)&&Object.hasOwn(indicators,code)&&Number.isSafeInteger(amount)&&amount>0)
  assert(!stocks.get(slug)[code],'Duplicate expected value '+slug+'/'+code)
  assert(/\.gov\.cn$/.test(new URL(url).hostname)&&title.trim()&&checkedAt)
  stocks.get(slug)[code]={numericValue:amount,textValue:null,period:'2025全年',unit:'元/人·年',
    scope:'全市常住居民（城乡合计）',method:'住户收支与生活状况调查，年度人均金额',sourceTitle:title,sourceUrl:url,checkedAt}
}
const original=await sql('compare-households-2025.sql')
for(const [slug,,title,url,cost,income] of tuples(original,'household_2025',['s','n','s','s','n','n'])){
  record(slug,'cost',cost,title,url,'2026-12-06');record(slug,'employment',income,title,url,'2026-12-06')
}
const d3=await sql('compare-households-2025-d3.sql')
const sources=new Map(tuples(d3,'d3_sources',['n','s','s']).map(([id,title,url])=>[id,{title,url}]))
const additions=tuples(d3,'d3_observations',['s','s','n','n'])
for(const [slug,code,sourceId,amount] of additions){
  const {title,url}=sources.get(sourceId)
  record(slug,code,amount,title,url,'2026-12-08')
}
const pairs=slugs.flatMap(left=>slugs.filter(right=>left!==right).map(right=>[left,right]))
const household=Object.keys(indicators)
const status=(a,b)=>{
  if([a,b].some(v=>!v||(v.numericValue==null&&!v.textValue?.trim())))return 'MISSING'
  if(['scope','unit','method'].some(k=>!a[k]||a[k]!==b[k])||[a.period,b.period].includes('UNSPECIFIED'))return 'INCOMPARABLE'
  return a.period===b.period?'COMPARABLE':'DIFFERENT_PERIOD'
}
let matrix,cities
for(const host of endpoints){
  const get=async path=>{const res=await fetch(host+'/api/content'+path,{signal:AbortSignal.timeout(12000)});assert.equal(res.status,200,path);return res.json()}
  cities=await get('/cities');assert.deepEqual(cities.map(c=>c.slug).sort(),[...slugs].sort())
  const profiles=new Map()
  for(const slug of slugs){
    const detail=await get('/cities/'+slug);assert.equal(detail.slug,slug)
    assert.deepEqual(detail.metrics.map(m=>m.code),dimensions)
    const metrics=Object.fromEntries(detail.metrics.map(m=>[m.code,m.value]))
    for(const code of household)assert.deepEqual(metrics[code],stocks.get(slug)[code]??null,slug+'/'+code)
    profiles.set(slug,metrics)
  }
  const rows=[]
  for(const [left,right] of pairs){
    const response=await get('/compare?left='+left+'&right='+right)
    assert.equal(response.leftCity.slug,left);assert.equal(response.rightCity.slug,right)
    assert.deepEqual(response.metrics.map(m=>m.code),dimensions)
    const statuses={}
    for(const m of response.metrics){
      const a=profiles.get(left)[m.code],b=profiles.get(right)[m.code]
      assert.deepEqual(m.left,a);assert.deepEqual(m.right,b)
      assert.equal(m.status,status(a,b),left+'/'+right+'/'+m.code)
      if(household.includes(m.code)){assert.equal(m.name,indicators[m.code]);assert.equal(m.kind,'NUMBER')}
      statuses[m.code]=m.status
    }
    rows.push({left,right,statuses})
  }
  for(const [params,code] of [['left=beijing&right=beijing',400],['left=unknown&right=shanghai',404],['left=beijing',400]]){
    assert.equal((await fetch(host+'/api/content/compare?'+params)).status,code)
  }
  if(matrix)assert.deepEqual(rows,matrix)
  matrix=rows
}
if(out)await writeFile(out+'/household-api.json',JSON.stringify({observations:Object.fromEntries(stocks),pairs:matrix},null,2))
console.log('PASS real HTTP: 8 city profiles, 56 ordered pairs x 6 dimensions, both sides, metadata, states and invalid parameters per endpoint.')
if(process.argv.includes('--api-only'))process.exit(0)

// Select a representative pair of newly covered cities, preferring complete pairs.
const newSlugs=new Set(additions.map(a=>a[0]))
const quality=([l,r])=>4*household.filter(k=>stocks.get(l)[k]&&stocks.get(r)[k]).length+Number(newSlugs.has(l))+Number(newSlugs.has(r))
const [left,right]=pairs.filter(([l])=>newSlugs.has(l)).sort((a,b)=>quality(b)-quality(a))[0]
const pairSlug=left+'-'+right
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
try{
  const page=await browser.newPage({reducedMotion:'reduce'})
  const errors=[];page.on('pageerror',e=>errors.push(e.message))
  for(const width of [1440,390]){
    await page.setViewportSize({width,height:width===390?844:900})
    await page.goto(site+'/compare?left='+left+'&right='+right)
    for(const code of household){
      const section=page.locator('#'+code),name=indicators[code]
      await page.locator('.dimensions a[href="#'+code+'"]').click()
      await section.getByRole('heading',{name,exact:true}).waitFor()
      const sides=[left,right].map(slug=>stocks.get(slug)[code])
      const comparable=status(...sides)==='COMPARABLE'
      await section.getByText(comparable?'同口径可比':'资料待补充',{exact:false}).first().waitFor()
      assert.equal(await section.locator('meter').count(),comparable?2:0)
      for(const [i,v] of sides.entries()){
        const card=section.locator('article').nth(i),slug=i?right:left
        assert.equal(await card.locator('h3').innerText(),cities.find(c=>c.slug===slug).name)
        if(!v){await card.locator('.missing').waitFor();assert.equal(await card.locator('.number').count(),0);continue}
        assert.equal(await card.locator('.number').innerText(),String(v.numericValue))
        const label=await card.locator('.numeric-observation').innerText(),definitions=await card.locator('dl').innerText()
        for(const s of [name,v.period,v.unit])assert(label.includes(s))
        for(const s of [v.scope,v.method])assert(definitions.includes(s))
        assert.equal(await card.locator('a').getAttribute('href'),v.sourceUrl)
        assert((await card.locator('a').innerText()).includes(v.sourceTitle))
        assert((await card.locator('small').innerText()).includes(v.checkedAt))
        if(comparable)assert.deepEqual(await card.locator('meter').evaluate(m=>[m.value,m.max]),[v.numericValue,Math.max(...sides.map(x=>x.numericValue))])
      }
      await page.evaluate(()=>document.fonts.ready);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      if(out)await page.screenshot({path:out+'/'+pairSlug+'-'+code+'-'+width+'.png'})
    }
    // An empty Content metric enables separately sourced public reference data.
    const sampleValues = {guangzhou:['32.20','7.99'],xiamen:['30.95','6.92'],beijing:['41.96','12.21'],
      shanghai:['37.17','10.09'],suzhou:['29.88','6.97'],harbin:['32.39','9.33']}
    for(const [i,slug] of [left,right].entries()){
      const article=page.locator('#transport article').nth(i)
      if(sampleValues[slug])assert.deepEqual(await article.locator('strong').allTextContents(),sampleValues[slug])
      else await article.locator('.route-example .missing').waitFor()
    }
    assert.equal(await page.locator('#transport .number, #transport meter').count(),0)
  }
  await page.locator('.city-return a[href="/explore/stories/'+right+'"]').click();await page.locator('#story-title').waitFor()
  await page.goBack();await page.locator('#cost h2').waitFor();assert.equal(await page.getByLabel('城市二').inputValue(),right)
  // A partially covered city still shows the other city's real observation.
  const partial=additions.map(a=>a[0]).concat(slugs).find(slug=>household.some(code=>!stocks.get(slug)[code]))
  if(partial){
    await page.goto(site+'/compare?left=beijing&right='+partial)
    const section=page.locator('#'+household.find(code=>!stocks.get(partial)[code]))
    await section.locator('article').nth(1).locator('.missing').waitFor()
    assert.equal(await section.locator('.number').count(),1)
    assert.equal(await section.locator('meter').count(),0)
  }
  assert.deepEqual(errors,[])
  console.log('PASS live Edge '+browser.version()+' at 1440x900 and 390x844: '+pairSlug+' observations, exact source links, meters, commute references and story return.')
}finally{await browser.close()}
