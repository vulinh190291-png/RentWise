// Repeatable production-build measurement; local gzip server, no backend or credentials.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {createServer} from 'node:http'
import {readFile,readdir,mkdir,writeFile} from 'node:fs/promises'
import {gzipSync} from 'node:zlib'
import path from 'node:path'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const dist=path.resolve('frontend/dist'),out=process.env.UI_SCREENSHOT_DIR
assert.ok(out,'UI_SCREENSHOT_DIR required');await mkdir(out,{recursive:true})
const files=await readdir(path.join(dist,'assets')),build=[]
for(const name of files.filter(n=>/\.(js|css)$/.test(n))){const b=await readFile(path.join(dist,'assets',name));build.push({name,bytes:b.length,gzipBytes:gzipSync(b).length})}
await writeFile(out+'/build.json',JSON.stringify(build,null,2))
const mime={'.js':'text/javascript','.css':'text/css','.html':'text/html','.json':'application/json','.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.svg':'image/svg+xml','.webp':'image/webp'}
const server=createServer(async(req,res)=>{
 try{const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);if(pathname.startsWith('/api/')){res.writeHead(503);res.end();return}
  const file=path.resolve(dist,'.'+(path.extname(pathname)?pathname:'/index.html'));if(!file.startsWith(dist+path.sep)){res.writeHead(403);res.end();return}
  const data=await readFile(file),ext=path.extname(file),zip=['.js','.css','.html','.json'].includes(ext)
  res.writeHead(200,{'Content-Type':mime[ext]||'application/octet-stream','Cache-Control':'no-store',...(zip?{'Content-Encoding':'gzip'}:{})});res.end(zip?gzipSync(data):data)
 }catch{res.writeHead(404);res.end()}
})
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const base='http://127.0.0.1:'+server.address().port
const browser=await chromium.launch({channel:'msedge',headless:true}),runs=[],errors=[]
try{
 for(const [route,width] of [['/',1440],['/',390],['/login',390]])for(let run=1;run<=3;run++){
  const context=await browser.newContext({viewport:{width,height:900}}),page=await context.newPage(),cdp=await context.newCDPSession(page)
  page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+new URL(r.url()).pathname)})
  await cdp.send('Network.enable');await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});await cdp.send('Network.emulateNetworkConditions',{offline:false,latency:40,downloadThroughput:200000,uploadThroughput:100000});await cdp.send('Emulation.setCPUThrottlingRate',{rate:4})
  await page.addInitScript(()=>{window.__perf={lcp:0,cls:0};new PerformanceObserver(list=>{for(const e of list.getEntries())window.__perf.lcp=e.startTime}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)window.__perf.cls+=e.value}).observe({type:'layout-shift',buffered:true})})
  await page.goto(base+route,{waitUntil:'networkidle'});await page.locator('h1').first().waitFor();await page.waitForTimeout(600)
  const result=await page.evaluate(()=>({fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,...window.__perf,resources:performance.getEntriesByType('resource').map(r=>({path:new URL(r.name).pathname,decoded:r.decodedBodySize,encoded:r.encodedBodySize,transfer:r.transferSize,duration:r.duration}))}))
  const js=result.resources.filter(r=>r.path.endsWith('.js')),css=result.resources.filter(r=>r.path.endsWith('.css'))
  const record={route,width,run,...result,jsDecoded:js.reduce((n,r)=>n+r.decoded,0),jsEncoded:js.reduce((n,r)=>n+r.encoded,0),cssDecoded:css.reduce((n,r)=>n+r.decoded,0)};runs.push(record)
  if(run===3)await page.screenshot({path:`${out}/${route==='/'?'home':'login'}-${width}.png`})
  console.log(JSON.stringify({route,width,run,jsDecoded:record.jsDecoded,cssDecoded:record.cssDecoded,fcp:record.fcp,lcp:record.lcp,cls:record.cls}))
  await context.close()
 }
 assert.deepEqual(errors,[])
 await writeFile(out+'/performance.json',JSON.stringify({browser:await browser.version(),conditions:{gzip:true,coldContexts:true,cacheDisabled:true,latencyMs:40,downloadBytesPerSecond:200000,cpuSlowdown:4,runsPerScenario:3,physicalDevice:false},runs,errors},null,2))
 if(process.env.PERF_ASSERT==='1')assert.ok(runs.filter(r=>r.route==='/').every(r=>r.jsDecoded<350000),'Home JS exceeds measured budget')
}finally{await browser.close();await new Promise(resolve=>server.close(resolve))}
