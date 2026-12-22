<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import {cityStories} from '../../data/cityStories'
import { homeStoryCovers } from '../../data/homeStoryCovers'
import {housingStories} from '../../data/housingShowcase'
import SourceList from '../../components/content/SourceList.vue'
import RelatedReading from '../../components/content/RelatedReading.vue'
import {livingForCity,compareLocation} from '../../data/crossBusiness'
import {cityParam} from '../../router/cityParams'
const route=useRoute(),router=useRouter()
const cityNotice=ref('')
import { loadCities, type ExploreCity } from '../../data/explore'
import { exploreNavigation } from '../../data/exploreNavigation'
import { useCitySelection } from '../../data/useCitySelection'

const CityMap = defineAsyncComponent(() => import('../../components/housing/CityMap.vue'))
const showMap = ref(false)
// Local cold-start observations: even a full-width 350px canvas lost the native notice.
// The actual client width is used, independent of device pixel ratio or orientation.
const mapFits = ref(document.documentElement.clientWidth > 350)
function checkMapWidth() {
  mapFits.value = document.documentElement.clientWidth > 350
  if (!mapFits.value) showMap.value = false
}
const cities = ref<ExploreCity[]>([])
const { query, selectedId, filtered, selected, selectCity } = useCitySelection(cities)
const loading = ref(true)
const failed = ref(false)
const selectedStory = computed(() => cityStories.find(story => story.id === selected.value?.id))
const portrait = computed(() => {
  const story = selectedStory.value
  if (!story) return
  const cover = homeStoryCovers.get(story.id)
  if (cover) return cover
  const photo = story.image
  if (!photo) return
  const { src, alt, width, height, author, work, license, licenseUrl, changes, caption } = photo
  return { src, alt, width, height, author, source: work, license, licenseUrl, note: caption + changes }
})
const detailOpen = ref(false)
const mapNotice = ref(false)
const courtyard = computed(() => housingStories.find(story => story.id === 'courtyard')!)
const search = ref<HTMLInputElement>()
const title = ref<HTMLElement>()
const mapButton = ref<HTMLButtonElement>()
let opener: HTMLButtonElement | undefined
let request: AbortController | undefined
watch(query, () => { detailOpen.value = false })
async function load() {
  request?.abort()
  const active = new AbortController(); request = active
  loading.value = true; failed.value = false; detailOpen.value = false
  const timeout = window.setTimeout(() => { if (request === active) { failed.value = true; loading.value = false; active.abort() } }, 12000)
  try {
    cities.value = await loadCities(active.signal)
    query.value = exploreNavigation.query
    if (exploreNavigation.city) selectCity(exploreNavigation.city)
    showMap.value = exploreNavigation.map && mapFits.value
    await applyCityParam()
  }
  catch { if (!active.signal.aborted) failed.value = true }
  finally { window.clearTimeout(timeout); if (!active.signal.aborted) loading.value = false }
}
async function applyCityParam() {
 if(!cities.value.length)return
 const id=cityParam(route.query.city,cities.value.map(city=>city.id))
 cityNotice.value=route.query.city!==undefined&&!id?'城市参数无效，请从现有目录选择。':''
 if(id){
  selectCity(id)
  await nextTick()
  if(route.query.city===id)detailOpen.value=true
 }
}
watch(()=>route.query.city,applyCityParam)
function rememberCity(id:string){void router.replace({path:'/explore',query:{city:id}})}
async function select(city: ExploreCity, event: MouseEvent) {
  opener = event.currentTarget as HTMLButtonElement
  selectCity(city.id); detailOpen.value = true; rememberCity(city.id)
  await nextTick(); title.value?.focus()
}
async function selectFromMap(id: string) {
  opener = document.querySelector<HTMLButtonElement>(`.amap-city-button[data-city-id="${id}"]`) ?? undefined
  if (!selectCity(id)) return
  rememberCity(id)
  await nextTick()
  detailOpen.value = true
  await nextTick(); title.value?.focus()
}
async function back() {
  detailOpen.value = false
  await nextTick()
  if (opener?.isConnected) opener.focus(); else search.value?.focus()
}
async function closeMap() { mapNotice.value = false; await nextTick(); mapButton.value?.focus() }
async function clearSearch() { query.value = ''; await nextTick(); search.value?.focus() }
async function browseDirectory() {
  showMap.value = false
  detailOpen.value = false
  await nextTick()
  search.value?.focus()
}
onMounted(() => {
  window.addEventListener('resize', checkMapWidth)
  void load()
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', checkMapWidth)
  request?.abort()
  exploreNavigation.map = showMap.value
  exploreNavigation.city = selectedId.value
  exploreNavigation.query = query.value
})
</script>

<template>
 <div class="explore" @keydown.esc="mapNotice ? closeMap() : back()">
  <a class="skip" href="#city-search">跳至城市搜索</a>

  <main class="rw-container">
   <section class="intro" aria-labelledby="explore-title"><div><p class="rw-kicker">EXPLORE / 中国城市居住笔记</p><h1 id="explore-title"><span>从一座城，</span><span>读懂一种生活。</span></h1><p>从院落、街巷到日常空间，探索不同的居住方式。<br class="desktop-break" />先认识一座城，再把观察带进自己的租住选择。</p></div><EditorialPhoto variant="banner" :src="courtyard.image" :width="courtyard.imageWidth" :height="courtyard.imageHeight"
    alt="法国乡间住宅与庭院参考摄影" :author="courtyard.photographer" :source="courtyard.source"
    license="Unsplash License" license-url="https://unsplash.com/license"
    description="法国乡间住宅 · 空间参考" note="该摄影用于空间观察，拍摄地点与本页城市档案无关。" priority /></section>
   <div class="section-heading"><div><p class="rw-kicker">01 / CITY NOTEBOOK</p><h2>城市不同，日常各有答案。</h2></div><button ref="mapButton" class="text-button" :aria-expanded="mapNotice" aria-controls="map-notice" @click="mapNotice=!mapNotice">地图接入说明</button></div>
   <section v-if="mapNotice" id="map-notice" class="notice"><h3>地图按需连接</h3><p>点击打开交互地图后连接高德服务。连接失败时仍可使用城市目录；地图版权与审图信息保留在画布内。</p><button class="rw-button" @click="closeMap">返回城市浏览</button></section>
   <div v-if="!mapFits && cities.length" class="narrow-map">
    <p role="status">当前宽度下地图审图信息可能显示不全。请横屏后打开地图，或直接使用城市目录。</p>
    <button class="text-button" @click="browseDirectory">浏览城市目录</button>
   </div>
   <button v-else-if="!showMap && cities.length" class="rw-button open-map" @click="detailOpen=false; showMap=true">打开交互地图</button>
   <p v-if="cityNotice" role="status">{{cityNotice}}</p>
   <div class="workspace" :class="{ 'detail-open': detailOpen, 'map-open': showMap }" :aria-busy="loading">
   <CityMap v-if="showMap && cities.length" :cities="cities" :selected-id="selectedId" @select="selectFromMap" @fallback="browseDirectory" />
    <section class="city-browser" aria-label="城市浏览">
     <label for="city-search">搜索城市、拼音或住宅特点</label><div class="search-row"><input id="city-search" ref="search" v-model="query" type="search" placeholder="试试：上海、Suzhou、院落" autocomplete="off" /><button v-if="query" class="clear" @click="clearSearch">清空搜索</button></div>
     <p v-if="loading" role="status">正在加载城市资料…</p>
     <div v-else-if="failed" role="alert" class="state"><h3>城市资料暂不可用</h3><p>请检查网络后重试。</p><button class="rw-button" @click="load">重新加载</button></div>
     <template v-else><p class="count" role="status">{{ filtered.length }} 座城市 · 内容样本，不是完整城市名录</p>
      <div v-if="!filtered.length" class="state"><h3>{{ cities.length ? '暂未找到匹配城市' : '城市资料正在整理' }}</h3><p>{{ cities.length ? '换个城市名、拼音或住宅关键词试试。' : '稍后再来看看。' }}</p></div>
      <ul v-else class="city-list"><li v-for="(city, index) in filtered" :key="city.id"><button class="city-choice" :aria-pressed="selected?.id===city.id" aria-controls="city-detail" @click="select(city,$event)"><span class="number">{{ String(index+1).padStart(2,'0') }}</span><span><strong>{{ city.name }}</strong><small>{{ city.pinyin }} · {{ city.tag }}</small></span><span aria-hidden="true">↗</span></button></li></ul>
     </template>
    </section>
    <article v-if="!loading && !failed && selected" id="city-detail" class="city-detail" aria-labelledby="city-title">
     <header class="detail-heading">
      <div class="city-heading">
       <button class="text-button back" @click="back"><span aria-hidden="true">← </span>返回城市列表</button>
       <p class="rw-kicker">{{ selected.pinyin }} / 城市档案</p>
       <h2 id="city-title" ref="title" tabindex="-1">{{ selected.name }}</h2>
       <p class="city-tag">{{ selected.tag }}</p>
      </div>
      <nav aria-label="延伸探索" class="city-actions">
       <RouterLink v-if="selectedStory" :to="`/explore/stories/${selected.id}`"
        :aria-label="`阅读 ${selected.name} 的住宅故事 ↗`">住宅故事 ↗</RouterLink>
       <RouterLink :to="compareLocation(selected.id)" :aria-label="`将 ${selected.name} 放入城市比较 ↗`">城市比较 ↗</RouterLink>
      </nav>
      <EditorialPhoto v-if="portrait" :key="selected.id" v-bind="portrait" class="city-photo" variant="preview">
       <template #label>
        <span v-if="selected.id === 'harbin'">呼兰 · 萧红故居</span>
        <span v-else-if="selected.id === 'lijiang'">玉湖村 · 洛克旧居</span>
       </template>
      </EditorialPhoto>
     </header>
     <div class="facts">
      <section><h3>地理与气候</h3><p>{{ selected.geography }}{{ selected.climate }}</p></section>
      <section><h3>居住文化</h3><p>{{ selected.culture }}</p></section>
      <section class="housing"><h3>空间样本</h3><div><h4>{{ selected.housingTitle }}</h4><p>{{ selected.housing }}</p></div></section>
     </div>
     <section class="risk">
      <h3>看房时，留意这些细节</h3>
      <p>{{ selected.risk }}</p>
      <small>编辑核对建议，不代表当地风险统计或法律意见。</small>
      <RouterLink to="/dashboard">开始风险学习 <span aria-hidden="true">↗</span></RouterLink>
     </section>
     <details :key="'sources-' + selected.id" class="sources">
      <summary>资料来源与范围 · 核验 {{ selected.updatedAt }}</summary>
      <p>气候仅作背景参考，不提供实时天气或房屋环境评估。历史案例不代表全市当代住宅。未提供城市分级、房价、租金或出租房源。</p>
      <SourceList :sources="selected.sources" suffix="（新窗口）" show-checked-at/>
     </details>
     <RelatedReading :key="selected.id" :items="livingForCity(selected.id)" title="延伸阅读 · Living"/>
    </article>
   </div>
  </main>

 </div>
</template>

<style scoped>
.explore { min-height:100vh; background:var(--rw-bg); color:var(--rw-ink); padding-bottom:24px; }
a { color:inherit; text-underline-offset:5px; }.skip { position:absolute; top:-100px; left:16px; background:white; padding:16px; z-index:10; }.skip:focus { top:16px; }
.intro { display:grid; grid-template-columns:1.5fr 1fr; gap:48px; align-items:center; padding:36px 0; }.intro h1 { font-size:clamp(28px,3.1vw,44px); font-weight:550; letter-spacing:-.05em; line-height:1.3; margin:20px 0; }.intro p:not(.rw-kicker) { font-size:14px; line-height:1.9; color:var(--rw-muted); }
.section-heading { display:flex; justify-content:space-between; align-items:center; gap:20px; padding:16px 0 24px; }.section-heading h2 { margin:8px 0 0; font-size:22px; font-weight:500; }.rw-kicker { color:var(--rw-muted); }.text-button { border:0; background:none; text-decoration:underline; text-underline-offset:5px; min-height:44px; padding:10px 4px; cursor:pointer; color:inherit; font-size:13px; }.notice { border:1px solid var(--rw-line); padding:24px; border-radius:16px; margin-bottom:24px; }.notice p { line-height:1.8; max-width:680px; }
.workspace { display:grid; grid-template-columns:minmax(280px,.85fr) minmax(0,1.6fr); border:1px solid var(--rw-line); border-radius:24px; background:#fff; overflow:hidden; }.city-browser { padding:28px; background:#f0efe9; }.city-browser label { font-size:13px; display:block; margin-bottom:12px; }.search-row { position:relative; }input { width:100%; min-height:48px; padding:12px; border:1px solid #aaa99f; border-radius:8px; background:white; color:var(--rw-ink); } .clear { display:block; border:0; background:none; text-decoration:underline; padding:10px 0; min-height:44px; cursor:pointer; }.count { font-size:11px; color:var(--rw-muted); line-height:1.7; margin:18px 0; }.city-list { list-style:none; margin:0; padding:0; }.city-choice { width:100%; display:flex; align-items:center; gap:16px; text-align:left; padding:17px 12px; background:none; border:0; border-top:1px solid #d9d7cf; color:inherit; cursor:pointer; border-radius:4px; }.city-choice:hover { background:#e6e4db; }.city-choice[aria-pressed=true] { background:var(--rw-ink); color:white; border-color:transparent; }.city-choice > span:nth-child(2) { flex:1; }.city-choice strong { font-size:19px; font-weight:500; }.city-choice small { display:block; font-size:11px; line-height:1.6; margin-top:6px; }.number { font-size:11px; opacity:.8; }
.open-map, .narrow-map { margin-bottom:20px; }
.city-detail { container-type:inline-size; min-width:0; padding:24px 40px 28px; }
.city-detail :is(h2,h3,h4,p) { margin:0; }
.city-detail p { font-size:15px; line-height:1.9; }
.city-detail small { display:block; font-size:13px; line-height:1.7; color:var(--rw-muted); }
h3 { font-size:16px; font-weight:550; margin:0 0 12px; }
.detail-heading {
 display:grid;
 grid-template-columns:minmax(0,1fr) minmax(0,44%);
 grid-template-rows:1fr auto;
 column-gap:24px;
 padding-bottom:16px;
}
.city-heading { align-self:center; }
.city-heading .back { padding:0; font-size:14px; }
.city-heading .rw-kicker { margin-top:16px; font-size:12px; font-weight:500; }
.city-heading h2 { width:fit-content; margin:6px 0; font-size:44px; letter-spacing:-.04em; font-weight:500; scroll-margin-top:130px; }
.city-heading .city-tag { font-size:17px; color:var(--rw-muted); }
.city-actions { display:flex; gap:8px 20px; align-items:center; flex-wrap:wrap; padding:18px 0 12px; }
.city-actions a, .risk a {
 display:inline-flex;
 align-items:center;
 gap:8px;
 min-height:44px;
 padding:10px 0;
 color:var(--rw-ink);
 font-size:14px;
 text-decoration:underline;
}
.city-actions a:first-child {
 border-radius:999px;
 padding-inline:18px;
 text-decoration:none;
 color:var(--rw-surface);
 background:var(--rw-ink);
}
.city-actions a:first-child:hover { background:#47463f; }
.city-photo { grid-column:2; grid-row:1 / 3; width:100%; align-self:center; }
.facts section {
 display:grid;
 grid-template-columns:130px minmax(0,1fr);
 gap:12px;
 padding:20px 0;
 border-top:1px solid var(--rw-line);
}
.facts h3, .housing h4, .risk h3 { font-size:16px; line-height:1.8; font-weight:550; }
.housing h4 { margin-bottom:4px; }
.risk { background:var(--rw-bg); padding:20px 24px 10px; border-radius:var(--rw-radius-sm); }
.risk p, .risk small, .risk a { margin-top:6px; }
.sources { margin-top:12px; font-size:13px; }
.sources summary { padding-block:12px; cursor:pointer; min-height:44px; line-height:1.7; color:var(--rw-muted); }
.sources p { font-size:13px; }
.sources :deep(ul) { padding-left:18px; }
.sources :deep(li) { margin:12px 0; overflow-wrap:anywhere; }
.sources :deep(a) { display:inline-block; color:inherit; padding-block:5px; text-underline-offset:5px; }
.sources :deep(small) { display:block; font-size:12px; color:var(--rw-muted); line-height:1.7; }
.city-detail .related-reading { margin-top:12px; padding:20px 0 0; }
.city-detail :deep(.related-kicker) { display:none; }
.city-detail :deep(.related-copy h2) { font-size:16px; font-weight:550; margin:0; }
.city-detail :deep(.related-copy li) { padding:0; }
.city-detail :deep(.related-copy h3) { margin:4px 0; }
.state { padding:24px 0; }
.state p { font-size:14px; line-height:1.8; }
@container (max-width:540px) {
 .detail-heading { display:block; }
 .city-heading .rw-kicker { margin-top:12px; }
 .city-heading h2 { display:inline-block; font-size:36px; margin-right:16px; }
 .city-heading .city-tag { display:inline-block; font-size:15px; }
 .city-actions { padding:12px 0 20px; }
 .city-photo { margin-inline:auto; }
 .facts section { grid-template-columns:minmax(0,1fr); gap:6px; padding:18px 0; }
 .housing h4 { font-size:15px; font-weight:500; }
 .risk { padding:16px 16px 8px; }
}
.workspace.map-open { grid-template-columns:minmax(0,1.65fr) minmax(0,1fr); grid-template-rows:auto 1fr; align-items:start; }
.map-open :deep(.city-map) { grid-column:1; grid-row:1; min-width:0; margin:0; padding:16px; }
.map-open .city-browser { grid-column:1; grid-row:2; padding:20px; align-self:stretch; }
.map-open .city-list { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:6px; }
.map-open .city-choice { padding:12px 8px; min-height:48px; gap:4px; }
.map-open .city-choice strong { font-size:15px; }.map-open .city-choice small,.map-open .city-choice .number,.map-open .city-choice > span:last-child { display:none; }
.map-open .city-detail { grid-column:2; grid-row:1 / span 2; padding:24px; }
@media(max-width:1100px) { .intro { gap:24px; }.city-browser { padding:20px; }.city-detail { padding:24px; }.section-heading h2 { font-size:20px; } }
@media(max-width:767px) {.intro { display:block; padding:24px 0; }.intro h1 { font-size:28px; }.intro h1 span { display:block; }.intro figure { margin-top:20px; }.intro :deep(.photo-frame) { width:100%; max-height:150px; }.desktop-break { display:none; }.section-heading { align-items:flex-start; flex-direction:column; gap:4px; padding-top:0; }.workspace { display:block; border-radius:16px; }.city-detail { display:none; padding:20px; }.detail-open .city-browser { display:none; }.detail-open .city-detail { display:block; }.city-choice { padding:18px 10px; } }

.intro h1{text-wrap:balance}
@media screen and (prefers-reduced-motion: no-preference) {
 .intro > div { animation: explore-slide var(--rw-reveal) var(--rw-ease); }
 .intro :deep(.photo-frame img) { animation: explore-pullback 540ms var(--rw-ease); }
}
@keyframes explore-slide {
 from { opacity: .4; transform: translateX(clamp(-16px, -1.25vw, -8px)); }
}
@keyframes explore-pullback {
 from { transform: translateX(-1%) scale(1.06); }
}
.count,.city-choice small{font-size:12px}
.city-choice{transition:background-color var(--rw-fast),color var(--rw-fast)}
@media(max-width:767px){.city-detail .sources :deep(a){min-height:44px}}

</style>

<style scoped>
@media(max-width:767px) {
 .narrow-map p { margin:0; font-size:14px; line-height:1.8; }
 /* Use the visible width on phones. Keep the SDK's own attribution clear of rounded corners. */
 .workspace.map-open { display:block; position:relative; margin-inline:calc(0px - var(--rw-gutter)); border-inline:0; border-radius:0; }
 .map-open :deep(.city-map) { padding:0; }
 .map-open .city-browser { padding:16px; }
 .map-open .city-list { grid-template-columns:repeat(2,minmax(0,1fr)); }
 /* Preserve the SDK viewport while the independent mobile detail is shown. */
 .map-open.detail-open :deep(.city-map) { position:absolute; top:0; left:0; width:100%; visibility:hidden; pointer-events:none; }
 .map-open .city-detail { padding:20px; }
}
</style>
