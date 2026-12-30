// Offline editorial checks. Read the same Vue/TypeScript exports as the application.
import assert from 'node:assert/strict'
import {readFileSync, writeFileSync, statSync, readdirSync} from 'node:fs'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {createServer} from 'vite'

const root = fileURLToPath(new URL('../', import.meta.url))
const server = await createServer({root, configFile:false, envFile:false, logLevel:'error', appType:'custom',
  server:{middlewareMode:true, hmr:false, watch:null}, optimizeDeps:{noDiscovery:true, include:[]}})
const required = (s, label) => assert.ok(typeof s === 'string' && s.trim(), label)
const fields = (v, names, label) => { for (const name of names.split(' ')) required(v?.[name], label+'.'+name) }
const list = (v, label) => { assert.ok(Array.isArray(v) && v.length > 0,label); return v }
function url(v,label) { required(v,label); assert.ok(URL.canParse(v) && new URL(v).protocol === 'https:',label) }
function date(v,label) {
  required(v,label); assert.match(v,/^\d{4}-\d\d-\d\d$/,label)
  const time = Date.parse(v+'T00:00:00Z'); assert.ok(Number.isFinite(time),label)
  assert.equal(new Date(time).toISOString().slice(0,10),v,label)
}
function keys(items,key,label) {
  const seen = new Set()
  for(const x of list(items,label)) {
    const id = x[key]; assert.match(id,/^[a-z0-9]+(?:-[a-z0-9]+)*$/,label+'.'+key)
    assert.ok(!seen.has(id),label+' duplicate '+id); seen.add(id)
  }
  return seen
}
function photo(p,label) {
  fields(p,'src alt author license',label)
  url(p.work??p.source,label+'.source'); url(p.licenseUrl,label+'.licenseUrl')
  required(p.changes??p.note,label+'.changes')
  for (const k of ['width','height']) assert.ok(Number.isSafeInteger(p[k]) && p[k]>0,label+'.'+k)
  assert.match(p.src,/^\/images\/(?:[\w.-]+\/)*[\w.-]+$/i,label+'.src'); let dir=join(root,'public')
  for (const name of p.src.slice(1).split('/')) {
    assert.ok(name!=='.' && name!=='..' && readdirSync(dir).includes(name), label+' missing or wrong case: '+p.src); dir=join(dir,name)
  }
  assert.ok(statSync(dir).isFile(),label+'.src')
}
function sources(rows,label,optional=false) {
  for(const [i,s] of list(rows,label+'.sources').entries()) {
    const where=label+'.sources['+i+']'; required(s.title,where+'.title')
    if (!optional || s.url !== undefined) url(s.url,where+'.url')
  }
}
function story(s,cityIds) {
  const label='cityStories/'+s.id
  assert.ok(cityIds.has(s.id), label+' has no city profile')
  fields(s,'city title deck',label); date(s.updated,label+'.updated'); sources(s.sources,label)
  if(s.image) photo(s.image,label+'.image')
  for(const sec of list(s.sections,label+'.sections')) {
    required(sec.title,label+'.sections.title')
    for(const p of list(sec.paragraphs??[sec],label+'.paragraphs')) {
      required(p.text,label+'.text')
      assert.ok(Number.isInteger(p.source) && p.source>=-1 && p.source<s.sources.length,label+' invalid source index '+p.source)
    }
  }
}
function article(a,categories,resolvePhoto) {
  const label='livingArticles/'+a.slug
  fields(a,'title deck author',label); assert.ok(categories.includes(a.category),label+'.category')
  date(a.updated,label+'.updated'); assert.equal(typeof a.featured,'boolean',label+'.featured')
  for(const s of list(a.sections,label+'.sections')) fields(s,'title text',label+'.section')
  list(a.tips,label+'.tips').forEach(t=>required(t,label+'.tip')); sources(a.sources,label,true)
  const p=resolvePhoto(a)
  if (a.cover || a.imageId !== undefined) { assert.ok(p,label+' unknown photo reference'); photo(p,label+'.cover') }
}
try {
  const load = name=>server.ssrLoadModule('/src/data/'+name+'.ts')
  const [{parseCityDirectory},{cityStories},{livingArticles,livingPhoto,livingCategories},{homeStoryCovers},{editorialConnections},{publicIndex}] =
    await Promise.all(['explore','cityStories','living','homeStoryCovers','crossBusiness','publicSearch'].map(load))
  const catalogue=JSON.parse(readFileSync(join(root,'public/data/explore-cities.json'),'utf8'))
  const cities=parseCityDirectory(catalogue);const cityIds=keys(cities,'id','explore-cities.json')
  for(const c of cities){sources(c.sources,'city/'+c.id);date(c.updatedAt,c.id+'.updatedAt');for(const s of c.sources)date(s.checkedAt,c.id+'.sources.checkedAt')}
  const stories=keys(cityStories,'id','cityStories'), articles=keys(livingArticles,'slug','livingArticles')
  cityStories.forEach(s=>story(s,cityIds)); livingArticles.forEach(a=>article(a,livingCategories,livingPhoto))
  assert.equal(livingArticles.filter(a=>a.featured).length,1,'Living directory needs one featured article')
  for(const [id,p] of homeStoryCovers){assert.ok(stories.has(id),'home cover unknown story '+id);photo(p,'homeStoryCovers/'+id)}
  const {compareCityPhotos}=await load('compareCityPhotos')
  const {storyIllustrations}=await load('storyIllustrations')
  assert.deepEqual(new Set(storyIllustrations.keys()),stories,'Story photos must match the published cities')
  for(const story of cityStories) {
    const pair=storyIllustrations.get(story.id)
    assert.equal(pair.length,2,story.id+' needs two illustrations')
    const works=new Set([story.image?.work])
    for(const [i,image] of pair.entries()) {
      const label='storyIllustrations/'+story.id+'/'+i
      photo(image,label)
      required(image.description,label+'.description')
      assert.ok(!works.has(image.source),label+' repeated work')
      works.add(image.source)
    }
  }
  const {landscapes}=await load('compareLandscapes')
  assert.deepEqual(new Set(landscapes.keys()),cityIds,'Compare needs one landscape per city')
  for(const [slug,image] of landscapes) {
    photo(image,'landscapes/'+slug)
    required(image.description,'landscapes/'+slug+'.description')
    assert.notEqual(image.src,compareCityPhotos.get(slug)?.src)
  }
  assert.deepEqual(new Set(compareCityPhotos.keys()),cityIds,'Compare needs one cityscape per city')
  for (const [slug,p] of compareCityPhotos) {
    photo(p,'compareCityPhotos/'+slug)
    assert.equal(p.src,'/images/cityscapes/'+slug+'.jpg')
    required(p.description,'compareCityPhotos/'+slug+'.description')
  }
  const {homes,culture,culturePhotos,commuteReport,commuteSamples,transitExamples,readingFor}=await load('compareReadings')
  assert.deepEqual(new Set(homes.keys()),cityIds)
  assert.deepEqual(new Set(culture.keys()),new Set(culturePhotos.keys()))
  for(const [slug,note] of [...homes,...culture]){
    assert.ok(cityIds.has(slug))
    fields(note,'title text','reading/'+slug)
    sources(note.sources,'reading/'+slug)
  }
  url(commuteReport,'commuteReport')
  assert.equal(commuteSamples.size,6)
  assert.equal(transitExamples.size,2)
  for(const slug of cityIds){
    for(const dimension of ['housing','culture']) photo(readingFor(slug,dimension)?.photo,dimension+'/'+slug)
    const sample=commuteSamples.get(slug),route=transitExamples.get(slug)
    assert.notEqual(!!sample,!!route,'expected one commute source for '+slug)
    if(sample){
      for(const n of [sample.minutes,sample.km])assert.ok(Number.isFinite(n)&&n>0,slug+' commute mean')
      assert.ok(['主城区','市辖区'].includes(sample.area))
    }else{
      fields(route,'route text title',slug)
      url(route.url,slug+' route source')
    }
  }
  for(const x of editorialConnections){assert.ok(stories.has(x.city)&&articles.has(x.article),'broken related reading '+x.city+'/'+x.article);required(x.reason,'editorial connection reason')}
  const allowed = new Set(['/dashboard',...Array.from(cityIds,id=>'/explore?city='+id),
    ...Array.from(stories,id=>'/explore/stories/'+id),...Array.from(articles,id=>'/living/'+id)])
  for(const e of publicIndex(cities)) assert.ok(allowed.has(e.path), 'broken search link '+e.path)
  // In-memory negative fixtures exercise the validators without altering any publication.
  assert.throws(()=>keys([cityStories[0],cityStories[0]],'id','cityStories'),/duplicate/)
  assert.throws(()=>photo({...cityStories[0].image,author:''},'fixture'),/author/)
  assert.throws(()=>photo({...cityStories[0].image,src:'/images/missing-example.jpg'},'fixture'),/missing/)
  assert.throws(()=>article({...livingArticles[0],cover:undefined,imageId:'unknown'},livingCategories,livingPhoto),/reference/)
  assert.throws(()=>story({...cityStories[0],sections:[{title:'x',text:'y',source:99}]},cityIds),/source index/)
  // Learning only accepts references published in this catalogue. CI checks drift without writing.
  const resource=join(root,'../learning-service/src/main/resources/personal-catalog.json')
  const references={story:[...stories].sort(),living:[...articles].sort(),cities:[...cityIds].sort()}
  if (process.argv.includes('--write-personal-catalog')) {
    writeFileSync(resource,JSON.stringify(references,null,2)+'\n')
  } else {
    assert.deepEqual(JSON.parse(readFileSync(resource,'utf8')),references,
      'Refresh the Learning resource with node tests/check-content.mjs --write-personal-catalog')
  }
  console.log('PASS catalogue:',cities.length,'profiles,',stories.size,'stories,',articles.size,'Living articles, attribution metadata, related reading, search targets, 5 invalid fixtures')
} finally { await server.close() }
