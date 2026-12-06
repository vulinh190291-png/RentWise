import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright')
const origin=process.env.FRONTEND_URL||'http://127.0.0.1:6192'
const browser=await chromium.launch({channel:'msedge'})
try {
 for(const width of [390,1440]){
 const page=await browser.newPage({viewport:{width,height:900}})
 const calls=[]
 await page.route(url=>url.pathname.startsWith('/api/'),r=>{
   const url=new URL(r.request().url());calls.push([r.request().method(),url.pathname])
   return r.fulfill({json:url.pathname.endsWith('/cities')?[{slug:'beijing',name:'北京'},{slug:'shanghai',name:'上海'}]:{metrics:['geography','housing','cost','transport','employment','culture'].map(code=>({code,name:code,status:'MISSING',kind:'NUMBER',left:null,right:null}))}})
 })
 await page.goto(origin+'/compare')
 await page.locator('#cost').waitFor()
 await page.getByText('算一算我的居住预算',{exact:true}).click()
 const box=page.locator('details.budget')
 const inputs=box.locator('input')
 for(const [idx,val] of ['5000','1800','900.50','100','199.50','1800','300'].entries())await inputs.nth(idx).fill(val)
 await box.getByText('3,900.00 元',{exact:true}).waitFor()
 assert.equal(await box.locator('dd').allTextContents().then(v=>v.join('|')),'3,000.00 元|2,000.00 元|36%|3,900.00 元')
 await inputs.nth(0).fill('0');await box.getByText('-3,000.00 元',{exact:true}).waitFor()
 await inputs.nth(1).fill('-1');await box.locator('input[aria-invalid=true]').waitFor()
 await box.getByRole('button',{name:'清空预算'}).click()
 await box.getByText('填写收入和四项月度费用后可查看预算。').waitFor()
 assert.equal(await page.locator('nav.dimensions a').count(),6)
 assert.deepEqual(calls,[['GET','/api/content/cities'],['GET','/api/content/compare']])
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
 await page.close()
 }
 console.log('PASS budget browser fixtures at 390/1440: real local calculation, reset, six dimension links, no budget requests')
}finally{await browser.close()}
