import assert from 'node:assert/strict'
import {visit} from './map-origin.mjs'
import {createRequire} from 'node:module'
import {mkdir} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
const out=process.env.UI_SCREENSHOT_DIR
async function ready(page) {
 for(let attempt=0;attempt<3;attempt++) {
  await page.waitForFunction(()=>document.querySelector('.canvas')?.dataset.stage==='ready'||document.querySelector('.city-map [role=alert]'),null,{timeout:35000})
  if(await page.locator('.city-map [role=alert]').count()) {
   console.log('Real map load failed; retry attempt '+(attempt+1))
   if(attempt===2)throw new Error('Map failed after two retries')
   await page.getByRole('button',{name:'重试地图'}).click()
  } else return
 }
}
try {
 for(const width of [320,390,1024,1440].filter(w=>!process.env.INTEGRATED_MOBILE_ONLY||w<768)) {
  const page=await browser.newPage({viewport:{width,height:width===320?568:width===390?844:width===1024?768:900}})
  await visit(page)
  const useMap=width!==320
  if(useMap){
   await page.getByRole('button',{name:'打开交互地图'}).click()
   await ready(page)
   assert.equal(await page.locator('.amap-city-button').count(),8)
  }else{
   await page.locator('.narrow-map').waitFor()
   assert.equal(await page.locator('.canvas').count(),0)
  }
  async function returnToList(id,name,query) {
   // Mobile returns to the selected profile. Close it before using search or the map.
   await page.getByRole('heading',{name,exact:true}).waitFor()
   if(useMap)await ready(page)
   if(width<768)await page.getByRole('button',{name:'返回城市列表'}).click()
   assert.equal(await page.getByRole('searchbox').inputValue(),query)
   assert.equal(await page.locator('.city-choice[aria-pressed=true] strong').innerText(),name)
   if(useMap)await page.waitForFunction(id=>document.querySelector('.canvas')?.dataset.selected===id,id)
  }
  const returnLink=page.locator('.story-page .top').getByRole('link',{name:useMap?'← 返回地图与城市目录':'← 返回城市目录'})
  for(const [id,name] of [['beijing','北京'],['shanghai','上海'],['suzhou','苏州']]) {
   if(useMap && width<768 && id!=='beijing') {
    await page.getByRole('searchbox').fill(name)
    await page.locator('.city-choice').click()
    await page.getByRole('button',{name:'返回城市列表'}).click()
   }
   const query=await page.getByRole('searchbox').inputValue()
   if(useMap)await page.getByRole('button',{name:'地图城市：'+name,exact:true}).click()
   else await page.locator('.city-choice').filter({hasText:name}).click()
   await page.getByRole('heading',{name,exact:true}).waitFor()
   await page.getByRole('link',{name:'阅读 '+name+' 的住宅故事 ↗'}).click()
   await page.waitForFunction(()=>document.querySelector('.story img')?.naturalWidth>0)
   assert.ok((await page.locator('.story-cover figcaption').innerText()).includes('CC'))
   if(out){await mkdir(out,{recursive:true});await page.screenshot({path:`${out}/integrated-story-${id}-${width}.png`,fullPage:true})}
   await returnLink.click()
   await returnToList(id,name,query)
   await page.goBack();await page.locator('#story-title').waitFor()
   await page.goForward();await returnToList(id,name,query)
  }
  await page.getByRole('searchbox').fill('Suzhou')
  await page.locator('.city-choice').click()
  await page.getByRole('link',{name:'阅读 苏州 的住宅故事 ↗'}).click()
  await returnLink.click()
  await returnToList('suzhou','苏州','Suzhou')
  await page.getByRole('searchbox').fill('')
  for(const name of ['广州','厦门','丽江','黄山','哈尔滨']) {
   await page.locator('.city-choice').filter({hasText:name}).click()
   await page.getByRole('link',{name:'阅读 '+name+' 的住宅故事 ↗',exact:true}).waitFor()
   await page.getByRole('button',{name:'返回城市列表'}).click()
  }
  if(useMap){await page.getByRole('button',{name:'全国视角',exact:true}).click();await page.waitForTimeout(3000)}
  else assert.equal(await page.locator('.canvas').count(),0)
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)
  if(out)await page.screenshot({path:`${out}/integrated-${useMap?'map':'directory'}-${width}.png`,fullPage:true})
  await page.close();console.log('PASS '+(useMap?'map':'directory only')+'/story navigation, history, search restoration, eight story entries: '+width)
 }
}finally{await browser.close()}
