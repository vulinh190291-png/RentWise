// Cold map evidence only. Do not read SDK source, modify the attribution or log request URLs.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {origin, visit, waitForOverview} from './map-origin.mjs'
import {mkdir,writeFile} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
const results=[]
const out=process.env.UI_SCREENSHOT_DIR
// Test actual rendered rectangles. Save the complete canvas for a separate tile and occlusion review.
async function inspect(page,kind,width,height,selector) {
 const canvas=page.locator(selector)
 await canvas.scrollIntoViewIfNeeded()
 const state=await canvas.evaluate(async el=>{
  await Promise.allSettled([...el.querySelectorAll('.amap-logo img')].map(img=>img.decode()))
  const box=el.getBoundingClientRect()
  function measure(node) {
   if (!node) return null
   const r=node.getBoundingClientRect(), s=getComputedStyle(node)
   return {width:r.width,height:r.height,left:r.left-box.left,top:r.top-box.top,
    visible:node.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}) && s.display!=='none' && r.width>0 && r.height>0,
    contained:r.left>=box.left && r.right<=box.right && r.top>=box.top && r.bottom<=box.bottom}
  }
  const logo=el.querySelector('.amap-logo img'),copyright=el.querySelector('.amap-copyright')
  const text=copyright?.textContent?.trim() || ''
  return {canvas:[box.width,box.height],logo:measure(logo),loaded:!!logo?.complete && logo.naturalWidth>0,
   copyright:measure(copyright),textLength:text.length,reviewNumber:/GS\s*[（(]\s*\d{4}[）)]\s*\d+/i.test(text)}
 })
 const observed=state.loaded && state.logo?.visible && state.logo.contained &&
  state.reviewNumber && state.copyright?.visible && state.copyright.contained
 if(out)await canvas.screenshot({path:out+'/attribution-'+(kind==='application'?'app':'minimal')+'-'+width+'.png'})
 return {kind,width,height,...state,observed:!!observed}
}
try {
 if(out)await mkdir(out,{recursive:true})
 for(const [width,height] of [[320,568],[390,844],[568,320],[1024,768],[1440,900]]) {
  const page=await browser.newPage({viewport:{width,height}})
  await visit(page)
  await page.locator('.city-choice').first().waitFor()
  if(width===320 && await page.locator('.narrow-map').isVisible()){
   assert.equal(await page.locator('.canvas').count(),0)
   assert.equal(await page.locator('.city-choice').count(),8)
   results.push({kind:'application',width,height,observed:false,fallback:'directory, landscape suggested',canvas:null})
   if(out)await page.screenshot({path:out+'/attribution-app-320.png',fullPage:true})
  }else{
   await page.getByRole('button',{name:'打开交互地图'}).click()
   await page.waitForFunction(()=>document.querySelector('.canvas')?.dataset.stage==='ready')
   const paint=await waitForOverview(page,page.locator('.canvas'),out && out+'/attribution-unconfirmed-'+width+'.png')
   results.push({...await inspect(page,'application',width,height,'.canvas'),paint})
  }
  await page.close()
 }
 // Separate full-width pages, same initial 2D parameters. Never resize a live map to test attribution.
 for(const width of [270,320,340,390,740]) {
  const page=await browser.newPage({viewport:{width,height:700}})
  await page.route(origin+'/__map_attribution_audit',route=>route.fulfill({contentType:'text/html',body:'<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head><body style="margin:0"><div id="map" style="height:360px"></div></body></html>'}))
  await visit(page,'/__map_attribution_audit')
  assert.equal(await page.locator('#map').evaluate(el=>el.clientWidth),width)
  await page.evaluate(async()=>{
   const config=await(await fetch('/map-local/config')).json()
   if(!config.key || config.serviceHost!=='/_AMapService')throw new Error('Invalid proxy configuration')
   window._AMapSecurityConfig={serviceHost:location.origin+config.serviceHost}
   await new Promise((resolve,reject)=>{
    const s=document.createElement('script')
    const timer=setTimeout(()=>reject(new Error('SDK timeout')),15000)
    s.src='https://webapi.amap.com/maps?v=2.0&key='+encodeURIComponent(config.key)
    s.onload=()=>{clearTimeout(timer);resolve()}
    s.onerror=()=>reject(new Error('SDK load failed'))
    document.head.append(s)
   })
   window.auditMap=new AMap.Map('map',{zoom:3,center:[104,30],viewMode:'2D',scrollWheel:false,animateEnable:false})
   await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(new Error('Map timeout')),15000)
    window.auditMap.on('complete',()=>{clearTimeout(timer);resolve()})
   })
  })
  await page.waitForTimeout(3500)
  assert.equal(await page.locator('style[data-vite-dev-id]').count(),0)
  results.push(await inspect(page,'minimal-no-project-css',width,700,'#map'))
  await page.evaluate(()=>window.auditMap.destroy())
  await page.close()
 }
 const missing=results.filter(row=>row.kind==='application' && !row.observed).map(row=>row.width)
 const minimal=results.filter(row=>row.kind!=='application')
 console.log(JSON.stringify({copyrightUnconfirmedAt:missing,minimalComparison:minimal.map(r=>[r.width,r.observed])}))
 assert.ok(minimal.find(r=>r.width===740)?.observed,'Wide control must have native attribution')
 if(missing.length){console.log('BLOCKED: full native attribution acceptance has not passed. Check directory fallback and minimum-width evidence.');process.exitCode=2}
}finally{
 await browser.close()
 if(out)await writeFile(out+'/attribution-audit.json',JSON.stringify(results,null,2))
}
