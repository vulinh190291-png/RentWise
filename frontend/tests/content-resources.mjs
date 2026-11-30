// Tests the real static-directory loader with controlled fetch, not a backend.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import ts from 'typescript'
const input=await readFile(new URL('../src/data/explore.ts',import.meta.url),'utf8')
const js=ts.transpileModule(input.replace('import.meta.env.BASE_URL',JSON.stringify('/')),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const fixture=JSON.parse(await readFile(new URL('../public/data/explore-cities.json',import.meta.url),'utf8'))
const {loadCities}=await import('data:text/javascript;base64,'+Buffer.from(js).toString('base64'))
let calls=0,fail=true
const previous=globalThis.fetch
globalThis.fetch=async()=>{calls++;return {ok:!fail,json:async()=>structuredClone(fixture)}}
try{
 await assert.rejects(loadCities(new AbortController().signal));fail=false
 const first=await loadCities(new AbortController().signal);assert.equal(calls,2);assert.equal(first.length,8)
 first[0].name='mutated UI copy';first[0].sources[0].title='mutated source'
 const second=await loadCities(new AbortController().signal);assert.equal(calls,2,'validated static data must be reused');assert.equal(second[0].name,fixture.cities[0].name);assert.equal(second[0].sources[0].title,fixture.cities[0].sources[0].title)
 const aborted=new AbortController();aborted.abort();await assert.rejects(loadCities(aborted.signal),{name:'AbortError'});assert.equal(calls,2)
 const fresh=async suffix=>(await import('data:text/javascript;base64,'+Buffer.from(js+'\n// '+suffix).toString('base64'))).loadCities
 const loadInvalid=await fresh('invalid');let valid=false
 globalThis.fetch=async()=>({ok:true,json:async()=>valid?structuredClone(fixture):{version:'wrong',cities:[]}})
 await assert.rejects(loadInvalid(new AbortController().signal));valid=true;assert.equal((await loadInvalid(new AbortController().signal)).length,8)
 const loadAborted=await fresh('aborted');const active=new AbortController()
 globalThis.fetch=async()=>({ok:true,json:async()=>{active.abort();return structuredClone(fixture)}})
 await assert.rejects(loadAborted(active.signal),{name:'AbortError'})
 let freshCalls=0;globalThis.fetch=async()=>{freshCalls++;return {ok:true,json:async()=>structuredClone(fixture)}}
 await loadAborted(new AbortController().signal);assert.equal(freshCalls,1)
 console.log('PASS static directory: failure retry, 8 cities, success cache, isolated returned copies, aborted cached read, malformed retry, aborted parse not cached')
}finally{globalThis.fetch=previous}
