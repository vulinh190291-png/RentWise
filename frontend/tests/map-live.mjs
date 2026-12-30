// Real map observation. Do not print request URLs, browser logs or key values.
import assert from 'node:assert/strict'
import {origin,visit,waitForOverview} from './map-origin.mjs'
import {createRequire} from 'node:module'
import {mkdir,writeFile} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
const out=process.env.UI_SCREENSHOT_DIR
const results=[{origin,browser:browser.version(),simulated:true}]
let districtRequests=0
const button=(page,name)=>page.getByRole('button',{name,exact:true})
const title=(page,name)=>page.getByRole('heading',{name,exact:true}).waitFor()
const zoom=page=>page.locator('.canvas').evaluate(el=>Number(el.dataset.zoom))
async function ready(page){
 await page.waitForFunction(()=>document.querySelector('.canvas')?.dataset.stage==='ready' || document.querySelector('.city-map [role=alert]'),null,{timeout:35000})
 assert.equal(await page.locator('.city-map [role=alert]').count(),0,'real map failed to load')
 assert.equal(await page.locator('.amap-city-button').count(),8,'real SDK must expose eight city nodes')
 assert.equal(await page.evaluate(()=>Boolean(window._AMapSecurityConfig?.securityJsCode)),false)
}
async function overview(page) {
 await page.waitForFunction(()=>{
  const canvas=document.querySelector('.canvas').getBoundingClientRect()
  const buttons=[...document.querySelectorAll('.amap-city-button')]
  return buttons.length===8 && buttons.every(node=>{
   const r=node.getBoundingClientRect()
   return r.left>=canvas.left && r.right<=canvas.right && r.top>=canvas.top && r.bottom<=canvas.bottom
  })
 })
 const level=await zoom(page)
 assert.ok(level>=3 && level<=6,'unexpected overview zoom '+level)
 return level
}
async function screenshot(page,slug) {
 // fullPage capture can transiently report a 1x1 viewport in Edge, correctly
 // triggering the narrow-width fallback. Capture only the visible viewport.
 if(out)await page.screenshot({path:out+'/'+slug+'.png'})
}
async function selectMarker(page,name,id,keyboard=false){
 const node=button(page,'地图城市：'+name)
 if(keyboard){await node.focus();await page.keyboard.press('Enter')}else await node.click()
 await title(page,name)
 assert.equal(await page.locator('.canvas').getAttribute('data-selected'),id)
 assert.ok(await page.locator('.canvas').evaluate(el=>el.clientWidth>0 && el.clientHeight>0),'mobile detail must preserve SDK dimensions')
 await button(page,'返回城市列表').click()
 await page.waitForFunction(id=>document.activeElement?.getAttribute('data-city-id')===id,id)
}
async function searchCity(page,query,name,id) {
 await page.getByRole('searchbox').fill(query)
 await page.locator('.city-choice').click()
 await title(page,name)
 await page.waitForFunction(id=>document.querySelector('.canvas')?.dataset.selected===id,id)
 await button(page,'返回城市列表').click()
 assert.equal(await button(page,'地图城市：'+name).getAttribute('aria-pressed'),'true')
 await button(page,'清空搜索').click()
}
async function goNational(page,level){
 await button(page,'全国视角').click()
 await page.waitForFunction(z=>Math.abs(Number(document.querySelector('.canvas')?.dataset.zoom)-z)<0.01,level)
 await overview(page)
}
try {
 if(out)await mkdir(out,{recursive:true})
 const sizes=[[320,568],[390,844],[1024,768],[1440,900]].filter(([w])=>!process.env.MAP_WIDTH || Number(process.env.MAP_WIDTH)===w)
 assert.ok(sizes.length,'No matching viewport')
 for(const [width,height] of sizes) {
  const page=await browser.newPage({viewport:{width,height}})
  const row={width,height}
  results.push(row)
  let configurationRequests=0
  page.on('request',r=>{
   const path=new URL(r.url()).pathname
   if(path.includes('/config/district'))districtRequests++
   if(path==='/map-local/config')configurationRequests++
  })
  await visit(page)
  await page.locator('.city-choice').first().waitFor()
  assert.equal(await page.locator('.city-choice').count(),8)
  if(width===320){
   await page.locator('.narrow-map').getByText(/横屏/).waitFor()
   assert.equal(await page.locator('.canvas').count(),0)
   assert.equal(await button(page,'打开交互地图').count(),0)
   await button(page,'浏览城市目录').click()
   assert.equal(await page.evaluate(()=>document.activeElement.id),'city-search')
   await page.getByRole('searchbox').fill('苏州')
   await page.locator('.city-choice').click()
   await title(page,'苏州')
   await button(page,'返回城市列表').click()
   await button(page,'清空搜索').click()
   assert.equal(configurationRequests,0)
   assert.equal(await page.evaluate(()=>Boolean(window.AMap)),false)
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)
   await page.locator('.narrow-map').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
   await screenshot(page,'map-directory-320')
   row.portrait='directory only; no SDK; attribution unavailable'
   // The map is not mounted until the user turns the device and explicitly opens it.
   await page.setViewportSize({width:568,height:320})
   row.landscape=[568,320]
  }
  const label=width===320?'568-landscape':String(width)
  await button(page,'打开交互地图').click()
  await ready(page)
  row.mapViewport=page.viewportSize()
  row.markers=await page.locator('.amap-city-button').count()
  row.sdk=await page.evaluate(()=>Boolean(window.AMap))
  assert.equal(row.sdk,true)
  row.canvas=await page.locator('.canvas').evaluate(el=>[el.clientWidth,el.clientHeight])
  row.overviewZoom=await overview(page)
  row.paint=await waitForOverview(page,page.locator('.canvas'),out && out+'/map-unconfirmed-'+label+'.png')
  await screenshot(page,'map-live-'+label)
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)
  if(width>=768) {
   const layout=await page.evaluate(()=>{
    const map=document.querySelector('.city-map').getBoundingClientRect(),detail=document.querySelector('.city-detail').getBoundingClientRect()
    return {ratio:map.width/(map.width+detail.width),sameRow:Math.abs(map.top-detail.top)<2}
   })
   assert.equal(layout.sameRow,true)
   assert.ok(layout.ratio>=0.60 && layout.ratio<=0.65)
  }
  await button(page,'放大').click()
  await page.waitForFunction(z=>Number(document.querySelector('.canvas')?.dataset.zoom)>z,row.overviewZoom)
  row.zoomIn=await zoom(page)
  await button(page,'缩小').click()
  await page.waitForFunction(z=>Number(document.querySelector('.canvas')?.dataset.zoom)<z,row.zoomIn)
  row.zoomOut=await zoom(page)
  await goNational(page,row.overviewZoom)
  await selectMarker(page,'北京','beijing')
  await selectMarker(page,'北京','beijing',true)
  await searchCity(page,'Shanghai','上海','shanghai')
  await searchCity(page,'Suzhou','苏州','suzhou')
  await goNational(page,row.overviewZoom)
  await selectMarker(page,'哈尔滨','harbin')
  await goNational(page,row.overviewZoom)
  await button(page,'地图城市：哈尔滨').focus()
  await page.keyboard.press('Enter')
  await title(page,'哈尔滨')
  await page.locator('.city-detail').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
  await screenshot(page,'map-detail-'+label)
  assert.equal(await page.locator('.amap-city-button').count(),8,'map must be preserved while viewing profile')
  await button(page,'返回城市列表').click()
  for(const name of ['北京','上海','广州','苏州','厦门','丽江','黄山','哈尔滨']) {
   await page.locator('.city-choice').filter({hasText:name}).click()
   await title(page,name)
   await button(page,'返回城市列表').click()
  }
  await button(page,'使用城市列表').click()
  assert.equal(await page.locator('.amap-maps').count(),0)
  await button(page,'打开交互地图').click()
  await ready(page)
  await overview(page)
  await button(page,'使用城市列表').click()
  assert.equal(await page.locator('.amap-maps').count(),0)
  if(width<768)await button(page,'菜单').click()
  await page.locator('.site-header').getByRole('link',{name:'Living',exact:true}).click()
  await page.locator('.living-page h1').waitFor()
  if(width<768)await button(page,'菜单').click()
  await page.locator('.site-header').getByRole('link',{name:'登录',exact:true}).click()
  await page.locator('input[type=password]').first().waitFor()
  row.interactions='Beijing and Harbin pointer + keyboard, Shanghai/Suzhou search, zoom in/out, national view, eight profiles, remount, Living and login page'
  await page.close()
  console.log(JSON.stringify(row))
 }
 const failurePage=await browser.newPage({viewport:{width:390,height:844}})
 await failurePage.route('**/map-local/config',route=>route.fulfill({status:503,body:'unavailable'}))
 await visit(failurePage)
 await button(failurePage,'打开交互地图').click()
 await failurePage.locator('.city-map [role=alert]').waitFor()
 await failurePage.locator('.city-map [role=alert]').evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
 await screenshot(failurePage,'map-proxy-failure')
 await button(failurePage,'重试地图').click()
 await failurePage.locator('.city-map [role=alert]').waitFor()
 await failurePage.locator('.city-choice').first().click()
 await title(failurePage,'北京')
 await button(failurePage,'返回城市列表').click()
 await failurePage.unroute('**/map-local/config')
 await button(failurePage,'重试地图').click()
 await ready(failurePage)
 await waitForOverview(failurePage,failurePage.locator('.canvas'),out && out+'/map-retry-unconfirmed.png')
 await screenshot(failurePage,'map-proxy-recovered')
 await button(failurePage,'使用城市列表').click()
 await failurePage.locator('.city-choice').first().click()
 await title(failurePage,'北京')
 results.push({scenario:'intercepted HTTP 503 twice, then real proxy restored on same page',directoryAndRealRetry:true})
 await failurePage.close()
 assert.equal(districtRequests,0,'static centers must remove runtime district requests')
 results.push({districtRequests})
 console.log('PASS real overview, navigation, repeated proxy failure and same-page recovery. Native attribution assessed separately.')
}finally{
 await browser.close()
 if(out)await writeFile(out+'/map-live-result'+(process.env.MAP_WIDTH||'')+'.json',JSON.stringify(results,null,2))
}
