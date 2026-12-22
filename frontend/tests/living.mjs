import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir} from 'node:fs/promises'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const browser=await chromium.launch({channel:'msedge',headless:true})
const base=process.env.UI_BASE_URL||'http://127.0.0.1:5181',out=process.env.UI_SCREENSHOT_DIR
try{const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message))
for(const width of [1440,1024,390,320]){
 await page.setViewportSize({width,height:900});await page.goto(base+'/living');await page.locator('h1').waitFor()
 await page.waitForFunction(()=>document.querySelectorAll('.living-row').length===12)
 for (const [category, slug, title] of [
  ['居住空间', 'life-by-the-window', '把窗边留给生活'],
  ['生活方式', 'dinner-for-one', '一个人住，也可以好好吃饭'],
  ['居住好物', 'furniture-that-moves', '搬家时也能带走的家具'],
  ['居住空间', 'room-to-breathe', '小房间，也可以有呼吸感'],
  ['居住空间', 'textures-and-colour', '用材质与色彩重新认识一个房间'],
  ['生活方式', 'the-first-hour-home', '回到家之后的一个小时'],
  ['生活方式', 'beauty-on-a-budget', '在有限的预算里建立生活美学'],
  ['居住好物', 'one-lamp-three-scenes', '一盏灯，三种生活场景'],
  ['居住好物', 'storage-in-plain-sight', '收纳的目的不是藏起所有东西'],
 ]) {
  const button = page.getByRole('button', {name: category, exact: true})
  await button.click()
  await page.waitForFunction(name => {
   const rows = [...document.querySelectorAll('.living-row')]
   return rows.length === 4 && rows.every(row => row.querySelector('.kicker').textContent.includes(name))
  }, category)
  assert.equal(await button.getAttribute('aria-pressed'), 'true')
  await page.locator('.living-row a[href="/living/' + slug + '"]').click()
  await page.getByRole('heading', {name: title, exact: true}).waitFor()
  const cover = page.locator('.photo-article img')
  await cover.evaluate(image => image.decode())
  assert.ok(await cover.evaluate(image => image.naturalWidth * 3 === image.naturalHeight * 4))
  await page.getByRole('link', {name: '← 返回 Living 目录'}).click()
 }
 await page.getByRole('button',{name:'全部',exact:true}).focus();await page.keyboard.press('Enter');await page.waitForFunction(()=>document.querySelectorAll('.living-row').length===12)
 await page.locator('.living-feature img').evaluate(e=>e.decode());assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)
 const gallery=page.locator('.living-grid')
 assert.equal(await gallery.locator('figure').count(),11)
 assert.equal(await gallery.locator('.teaser-note blockquote').count(),1)
 const first=gallery.locator('.living-row').first()
 await first.locator('summary').click()
 assert.equal(await first.locator('.credit-details a:visible').count(),2)
 await first.locator('summary').click()
 const lastPhoto=gallery.locator('.living-row:has(img)').last()
 const href=await lastPhoto.locator('h3 a').getAttribute('href')
 await lastPhoto.scrollIntoViewIfNeeded()
 await lastPhoto.locator('img').waitFor()
 await lastPhoto.locator('img').evaluate(img=>img.decode())
 const y=await page.evaluate(()=>scrollY)
 const box=await lastPhoto.locator('img').boundingBox()
 await page.mouse.click(box.x+box.width/2,box.y+box.height/2)
 await page.waitForURL(base+href)
 await page.locator('.living-reading').waitFor()
 assert.equal(await page.locator('.living-more h3 a').count(),2)
 assert.equal(await page.locator('.living-more h3 a[href="'+href+'"]').count(),0)
 await page.goBack()
 await page.waitForFunction(saved=>Math.abs(scrollY-saved)<5,y,{timeout:2500})
 if(out){await mkdir(out,{recursive:true});await page.screenshot({path:`${out}/living-${width}.png`,fullPage:true})}
 for(const slug of ['room-for-everyday','a-moment-outside','objects-that-stay']){
  await page.goto(base+'/living/'+slug);await page.getByRole('heading',{name:'署名、来源与阅读边界'}).waitFor()
  assert.equal(await page.locator('.living-reading section').count(),4)
  if(slug==='objects-that-stay')await page.getByText('专题摄影待补充',{exact:false}).waitFor();else{
   await page.locator('.photo-article img').evaluate(e=>e.decode())
   assert.equal(await page.locator('.photo-article figcaption a').count(),2)
   const inset=page.locator('.living-reading figure')
   await inset.scrollIntoViewIfNeeded()
   await inset.locator('img').waitFor()
   await inset.locator('img').evaluate(e=>e.decode())
   assert.equal(await inset.locator('figcaption a').count(),2)
  }
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false)
  if(out)await page.screenshot({path:`${out}/${slug}-${width}.png`,fullPage:true})
  await page.getByRole('link',{name:'← 返回 Living 目录'}).click();await page.waitForURL('**/living')
 }
}
await page.goto(base+'/living/missing');await page.getByRole('heading',{name:'专题尚未发布'}).waitFor()
await page.goto(base+'/')
await page.getByRole('button',{name:'菜单',exact:true}).click()
await page.getByRole('navigation',{name:'主导航'}).getByRole('link',{name:'Living',exact:true}).click()
await page.waitForURL('**/living')
await page.route('**/images/**',r=>r.abort());await page.goto(base+'/living/room-for-everyday');await page.locator('.photo-article').getByText('摄影暂时无法加载，文字内容仍可阅读。').waitFor();await page.getByRole('heading',{name:'先走一遍，再决定摆放'}).waitFor()
assert.deepEqual(errors,[]);console.log('PASS Living: 4 widths, categories/keyboard, 12 articles, credits/placeholder, missing slug, home navigation, image fallback')
}finally{await browser.close()}
