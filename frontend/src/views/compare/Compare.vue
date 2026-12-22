<script setup lang="ts">
import {vReveal} from '../../directives/reveal'
import {computed,ref,watch,onMounted,onUnmounted,nextTick} from 'vue'
import {RouterLink,useRoute,useRouter} from 'vue-router'
import {comparePair} from '../../router/cityParams'
import {cityLocation,learningFromCompare} from '../../data/crossBusiness'
import RelatedReading from '../../components/content/RelatedReading.vue'
import {cityStories} from '../../data/cityStories'
import { readingFor, commuteReport, commuteSamples, transitExamples } from '../../data/compareReadings'
import { landscapes } from '../../data/compareLandscapes'
import { loadCities, type ExploreCity } from '../../data/explore'
import PersonalBudget from '../../components/compare/PersonalBudget.vue'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import SaveComparePlan from '../../components/workspace/SaveComparePlan.vue'
import {compareCities, type CompareCity} from '../../api/compareCities'
type Value={textValue:string|null;numericValue:number|null;period:string;unit:string;scope:string;method:string;sourceTitle:string;sourceUrl:string;checkedAt:string}
type Row={code:string;name:string;kind:string;status:'COMPARABLE'|'DIFFERENT_PERIOD'|'INCOMPARABLE'|'MISSING';left:Value|null;right:Value|null}
const route=useRoute(),router=useRouter()
const cities=ref<CompareCity[]>([]),left=ref('beijing'),right=ref('shanghai'),rows=ref<Row[]>([]),loading=ref(false),error=ref(''),paramNotice=ref('')
const dimensionNames: Record<string, string> = {cost:'居住成本', employment:'就业发展'}
const states={COMPARABLE:'同口径可比',DIFFERENT_PERIOD:'统计时期不同',INCOMPARABLE:'口径不足或不同，仅并列阅读',MISSING:'资料待补充'}
let controller:AbortController|undefined
const pendingSelection=ref(false),comparePage=ref<HTMLElement>()
function selectionChanged(){controller?.abort();pendingSelection.value=true;loading.value=false;rows.value=[];error.value='';paramNotice.value='选择已更改，请点击查看生活图鉴。'}
async function submit(){
 if(!left.value || !right.value || left.value===right.value)return
 if(route.query.left===left.value&&route.query.right===right.value)await load()
 else await router.push({path:'/compare',query:{left:left.value,right:right.value}})
}
async function load(){
 controller?.abort();const request=new AbortController();controller=request;pendingSelection.value=false;loading.value=true;error.value='';rows.value=[]
 const timer=window.setTimeout(()=>{if(controller===request){request.abort();loading.value=false;error.value='城市资料加载超时，请稍后重试。'}},12000)
 try{
  if(!cities.value.length){
   const data=await compareCities(request.signal)
   if(request.signal.aborted)return
   cities.value=data
  }
  if(cities.value.length<2){error.value='可用城市不足两座，暂时无法比较。';return}
  const pair=comparePair(route.query,cities.value.map(c=>c.slug))
  if (route.query.from==='saved' && (pair.invalid || !route.query.left || !route.query.right)) {
    left.value='';right.value='';paramNotice.value='';error.value='方案中的城市暂不可用，请重新选择城市或返回个人空间。';return
  }
  left.value=pair.left;right.value=pair.right
  paramNotice.value=pair.invalid?'城市参数无效或重复，已恢复为可用的不同城市组合。':''
  const response=await fetch(`/api/content/compare?left=${encodeURIComponent(left.value)}&right=${encodeURIComponent(right.value)}`,{signal:request.signal})
  if(!response.ok)throw Error()
  const data=await response.json();if(!Array.isArray(data.metrics))throw Error()
  if(request.signal.aborted||controller!==request)return
  rows.value=data.metrics

 }catch{if(!request.signal.aborted&&controller===request)error.value='城市资料暂时无法加载，请检查服务后重试。'}
 finally{window.clearTimeout(timer);if(controller===request)loading.value=false}
}
function focusDimension(code:string) {
 const section=document.getElementById(code)
 section?.scrollIntoView({block:'start',behavior:'instant'})
 section?.querySelector<HTMLElement>('h2')?.focus({preventScroll:true})
}
async function retry() {
 const trigger=document.activeElement
 await load()
 await nextTick()
 // Do not steal focus if the reader moved elsewhere while the request was pending.
 if(document.activeElement!==trigger && document.activeElement!==document.body)return
 comparePage.value?.querySelector<HTMLElement>('.compare-section h2, .compare-state')?.focus({preventScroll:true})
}
watch(()=>[route.query.left,route.query.right,route.query.from],()=>{if(route.path==='/compare')void load()})
// The city directory adds context only. It must not block the live comparison or the budget.
const profiles = ref<ExploreCity[]>([])
const profileRequest = new AbortController()
onMounted(async () => {
  void load()
  try {
    profiles.value = await loadCities(profileRequest.signal)
  } catch {
    // Keep the API text and its own source if the optional directory is unavailable.
  }
})
onUnmounted(() => { controller?.abort(); profileRequest.abort() })
const story = (slug: string) => cityStories.find(s => s.id === slug)

function geographyFor(slug: string, value: Value | null) {
  const profile = profiles.value.find(city => city.id === slug)
  const reference = profile?.sources[0]
  // Only combine climate and geography when the same reference supports both.
  const observation = value?.textValue?.trim() ? value : null
  const sameSource = !observation || observation.sourceUrl === reference?.url
  // Some Explore entries append their housing example after the geographic description.
  const text = observation?.textValue || profile?.geography.split('；')[0]
  const source = observation
    ? { title: observation.sourceTitle, url: observation.sourceUrl, checkedAt: observation.checkedAt }
    : reference
  return {
    photo: landscapes.get(slug),
    text: text && !text.endsWith('。') ? text + '。' : text,
    climate: sameSource ? profile?.climate : undefined,
    source,
    period: observation?.period === 'UNSPECIFIED' ? undefined : observation?.period,
  }
}

// Keep editorial text and third-party samples out of the API's comparability calculation.
const sections = computed(() => rows.value.map(row => {
  const isGeography = row.code === 'geography' && row.kind === 'TEXT'
  const useSamples = row.code === 'transport' && row.status === 'MISSING' && !row.left && !row.right
  const sides = [left.value, right.value].map((slug, n) => ({
    slug, name: cities.value.find(c => c.slug === slug)?.name,
    value: n === 0 ? row.left : row.right,
    geography: isGeography ? geographyFor(slug, n === 0 ? row.left : row.right) : undefined,
    reading: readingFor(slug, row.code),
    sample: useSamples ? commuteSamples.get(slug) : undefined,
    routeExample: useSamples ? transitExamples.get(slug) : undefined,
  }))
  const hasSamples = sides.some(side => side.sample)
  let label = states[row.status]
  if (isGeography) {
    label = '城市自然概况 · 并列阅读'
  } else if (sides.some(side => side.reading)) {
    label = row.code === 'housing' ? '当代住宅实例' : '城市文化选读'
  } else if (useSamples) {
    if (hasSamples) label = '2024 年 · 百度地图通勤样本'
    else if (sides.some(side => side.routeExample)) label = '公交接驳实例'
  }
  return { ...row, sides, label, hasSamples, useSamples }
}))
</script>

<template>
  <main ref="comparePage" class="compare-page" :aria-busy="loading">
    <header class="compare-intro">
      <div>
        <p>COMPARE / PLACES &amp; POSSIBILITIES</p>
        <h1>两座城市，两种日常。</h1>
        <p>从窗外的风景，到每天上班的路。选两座城，看看生活会有什么不同。</p>
      </div>
      <img src="/images/compare-two-banks.webp" alt="" width="1942" height="809" fetchpriority="high">
    </header>
    <PersonalBudget />
    <div class="selection-heading">
      <h2 id="pair-heading">双城对照</h2>
      <SaveComparePlan v-if="!loading && !error && !pendingSelection && rows.length" :left="left" :right="right" />
    </div>
    <form aria-labelledby="pair-heading" @submit.prevent="submit">
      <label>城市一
        <select aria-label="城市一" v-model="left" @change="selectionChanged">
          <option v-for="c in cities" :key="c.slug" :value="c.slug" :disabled="c.slug===right">{{ c.name }}</option>
        </select>
      </label>
      <label>城市二
        <select aria-label="城市二" v-model="right" @change="selectionChanged">
          <option v-for="c in cities" :key="c.slug" :value="c.slug" :disabled="c.slug===left">{{ c.name }}</option>
        </select>
      </label>
      <button :disabled="loading||cities.length<2||left===right">{{ loading ? '读取中…' : '查看生活图鉴' }}</button>
    </form>
    <p v-if="paramNotice" role="status">{{ paramNotice }}</p>
    <nav v-if="cities.length>=2 && left && right" aria-label="对比城市阅读" class="city-return">
      <div v-for="slug in [left,right]" :key="slug">
        <RouterLink :to="cityLocation(slug)">返回 {{ cities.find(c=>c.slug===slug)?.name }} 城市档案 ↗</RouterLink>
        <RouterLink v-if="story(slug)" :to="'/explore/stories/'+slug">阅读 {{ story(slug)?.city }} 住宅故事 ↗</RouterLink>
      </div>
    </nav>
    <nav class="dimensions" aria-label="六维导航">
      <a v-for="row in rows" :key="row.code" :href="'#'+row.code" @click.prevent="focusDimension(row.code)">{{ dimensionNames[row.code] ?? row.name }}</a>
    </nav>
    <p v-if="loading" role="status">正在读取城市资料…</p>
    <div v-if="error" role="alert" class="compare-state" tabindex="-1">
      <p>{{ error }}</p><button @click="retry">重试</button>
    </div>
    <p v-if="!loading && !error && !rows.length && !pendingSelection" class="compare-state" tabindex="-1" role="status">暂时没有指标资料。</p>

    <Transition name="content" mode="out-in">
      <div :key="left+right">
        <section v-for="(row,index) in sections" :id="row.code" :key="left+right+row.code" v-reveal class="compare-section" :class="row.code">
          <p>0{{ index+1 }} / {{ row.label }}</p>
          <h2 tabindex="-1">{{ row.name }}</h2>
          <div class="pair">
            <article v-for="side in row.sides" :key="side.slug">
              <h3>{{ side.name }}</h3>
              <div v-if="side.geography" class="landscape">
                <EditorialPhoto v-if="side.geography.photo" :key="side.geography.photo.src"
                  class="cityscape" variant="preview" v-bind="side.geography.photo" />
                <p v-if="side.geography.text">{{ side.geography.text }}{{ side.geography.climate }}</p>
                <p v-else class="missing">暂缺这座城市的地理资料。</p>
                <div v-if="side.geography.source" class="geography-source">
                  <a :href="side.geography.source.url" target="_blank" rel="noopener noreferrer">{{ side.geography.source.title }} ↗</a>
                  <span v-if="side.geography.period">{{ side.geography.period }}</span>
                  <time v-if="side.geography.source.checkedAt" :datetime="side.geography.source.checkedAt">核验于 {{ side.geography.source.checkedAt }}</time>
                </div>
              </div>
              <div v-else-if="side.reading" class="city-reading">
                <EditorialPhoto v-if="side.reading.photo" :key="side.reading.photo.src"
                  class="cityscape" variant="preview" v-bind="side.reading.photo" />
                <h4>{{ side.reading.title }}</h4>
                <p>{{ side.reading.text }}</p>
                <div v-if="side.reading.tip" class="viewing-tip">
                  <span>看房时</span><p>{{ side.reading.tip }}</p>
                </div>
                <div class="reading-sources">
                  <a v-for="source in side.reading.sources" :key="source.url" :href="source.url"
                    target="_blank" rel="noopener noreferrer">{{ source.title }} ↗</a>
                  <RouterLink v-if="!side.reading.sources.length" :to="'/explore/stories/'+side.slug">阅读故事与资料来源 ↗</RouterLink>
                </div>
              </div>
              <template v-else-if="side.sample">
                <div class="commute-values">
                  <span><strong>{{ side.sample.minutes.toFixed(2) }}</strong> 分钟</span>
                  <span><strong>{{ side.sample.km.toFixed(2) }}</strong> 公里</span>
                </div>
                <p class="commute-label">工作日高峰 · 单程平均 · 至少一端位于{{ side.sample.area }}</p>
              </template>
              <div v-else-if="side.routeExample" class="route-example">
                <h4>{{ side.routeExample.route }}</h4>
                <p>{{ side.routeExample.text }}</p>
                <p class="missing">未收录同口径通勤均值。出行前请核对最新线路。</p>
                <a :href="side.routeExample.url" target="_blank" rel="noopener noreferrer">{{ side.routeExample.title }} ↗</a>
              </div>
              <template v-else-if="side.value">
                <p v-if="side.value.textValue">{{ side.value.textValue }}</p>
                <div v-if="side.value.numericValue!==null" class="numeric-observation">
                  <span>{{ row.name }} · {{ side.value.period }}</span>
                  <strong class="number">{{ side.value.numericValue }}</strong>
                  <span>{{ side.value.unit }}</span>
                </div>
                <meter v-if="row.status==='COMPARABLE' && row.kind==='NUMBER' && side.value.numericValue!==null && side.value.numericValue>=0"
                  min="0" :max="Math.max(Number(row.left?.numericValue),Number(row.right?.numericValue),1)"
                  :value="side.value.numericValue" :aria-label="row.name" />
                <dl>
                  <dt>统计时期</dt><dd>{{ side.value.period==='UNSPECIFIED' ? '原资料未明确统计时期' : side.value.period }}</dd>
                  <dt>单位 / 口径</dt><dd>{{ side.value.unit }} / {{ side.value.scope }} / {{ side.value.method }}</dd>
                </dl>
                <a :href="side.value.sourceUrl" target="_blank" rel="noopener noreferrer">{{ side.value.sourceTitle }} ↗</a>
                <small>来源核验 {{ side.value.checkedAt }}</small>
              </template>
              <p v-else class="missing">—<br>尚无已核验资料，不估算、不补零。</p>
            </article>
          </div>
          <p v-if="row.code==='housing'" class="scope-note">照片展示城市风貌。文字选取本市住宅实例，具体楼栋未必在画面中。</p>
          <div v-if="row.hasSamples" class="sample-note">
            <p>百度地图汇总居住地与工作地之间的各类出行方式。各城取样范围有差异，行业均值仅供参考。看房前可用自己的起终点，在上班时段查一次路线。</p>
            <a :href="commuteReport" target="_blank" rel="noopener noreferrer">百度地图《2024 年度中国城市交通报告》附件 3 · PDF ↗</a>
          </div>
          <p v-else-if="row.code==='transport' && !row.useSamples">观察建议：以自己的起终点和出行时段核对路线，城市概况不代表个人通勤。</p>
          <p v-if="row.code==='cost'">居民整体消费支出不等于个人租房预算或租金。</p>
          <p v-if="row.code==='employment'">全体居民人均可支配收入不等于就业人员平均工资。</p>
          <RouterLink v-if="['housing','cost'].includes(row.code)" class="dimension-learn" to="/dashboard">{{ row.code==='housing' ? '从维修与使用责任，继续学习租约知识' : '把费用问题带进租约，开始风险学习' }} ↗</RouterLink>
        </section>
      </div>
    </Transition>
    <RelatedReading v-if="rows.length && !loading && !error" :items="learningFromCompare" title="把比较，变成更具体的问题。" />
    <aside class="module-note">资料缺失不代表城市表现较差。住宅与文化实例仅涉及局部街区。本页不提供房源、城市排名或迁居建议。</aside>
  </main>
</template>
<style scoped>
.cityscape { max-width: none; margin-bottom: 20px; }
.cityscape :deep(.photo-frame) { aspect-ratio: 16 / 9; background: var(--rw-sand); }
.cityscape :deep(.photo-frame img) { object-fit: cover; object-position: var(--city-position); }
.cityscape :deep(figcaption) { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 12px; }
.cityscape :deep(.photo-description) { margin-right: auto; }
.cityscape :deep(.photo-credit) { max-width: 100%; }
.cityscape :deep(.credit-details a) { display: inline-block; }
.culture .cityscape :deep(.photo-frame) { aspect-ratio: 2 / 1; }
.city-reading h4, .route-example h4 {
  font-size: clamp(21px, 1.65vw, 25px);
  font-weight: 500;
  letter-spacing: -.025em;
  line-height: 1.5;
  margin: 0 0 12px;
}
.city-reading p, .route-example p { margin: 0; max-width: 36em; }
.viewing-tip { display: flex; align-items: baseline; gap: 14px; padding: 16px 0; margin-top: 20px; border-top: 1px solid var(--rw-line); }
.viewing-tip span { flex-shrink: 0; font-size: 13px; }
.viewing-tip p { font-size: 15px; color: var(--rw-muted); }
.reading-sources { display: flex; flex-wrap: wrap; gap: 0 20px; margin-top: 8px; }
.reading-sources a, .sample-note a, .route-example a {
  display: inline-flex; align-items: center; min-height: 44px;
  font-size: 14px; text-underline-offset: 4px; color: var(--rw-muted);
}
.sample-note, .scope-note { margin: 22px 0 0; max-width: 62em; color: var(--rw-muted); font-size: 14px; }
.sample-note p { margin: 0; }
.commute-values { display: flex; flex-wrap: wrap; gap: 12px 32px; font-variant-numeric: tabular-nums; }
.commute-values span { display: flex; align-items: baseline; gap: 8px; font-size: 14px; }
.commute-values strong { font-size: clamp(30px, 3.15vw, 46px); font-weight: 500; line-height: 1.35; letter-spacing: -.03em; }
.commute-label { color: var(--rw-muted); font-size: 14px; margin: 8px 0 0; }
.route-example .missing { font-size: 14px; margin: 8px 0; }
@media(max-width:767px) {
  .viewing-tip { display: block; }
  .viewing-tip p { margin-top: 6px; }
  .commute-values { column-gap: 18px; }
  .reading-sources { display: grid; }
}

.city-return>div{display:flex;flex-wrap:wrap;gap:12px 24px}.city-return a,.dimension-learn{display:inline-flex;align-items:center;min-height:44px;font-size:14px}.city-return{justify-content:space-between;border-bottom:1px solid var(--rw-line)}.dimension-learn{margin-top:20px}.compare-page{width:min(1200px,calc(100% - 40px));margin:auto;color:var(--rw-ink)}.compare-page nav{display:flex;flex-wrap:wrap;gap:24px;padding:20px 0}.compare-page a{color:inherit;text-underline-offset:5px}.compare-page h2{font-size:32px;font-weight:500}.compare-page p{line-height:1.9}select,button{min-height:44px;padding:10px 18px;font:inherit;border:1px solid #aaa;background:var(--rw-bg);border-radius:8px}button{cursor:pointer}.dimensions{position:sticky;top:0;background:var(--rw-bg);z-index:2;border-bottom:1px solid #ccc}.dimensions a{padding:10px 0}.compare-section{padding:40px 0;border-bottom:1px solid #ccc;scroll-margin-top:130px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:40px}.pair article{min-width:0}h3{font-size:24px}.missing{font-size:22px;color:#747068}.number{font-size:48px;display:block}dl,small{font-size:12px;line-height:1.8}dd{margin:0 0 8px}small{display:block}.employment article{background:#eeece6;padding:24px}.transport article{border-left:2px solid #999;padding-left:20px}.content-enter-active{transition:opacity var(--rw-fast)}.content-enter-from{opacity:0}meter{width:100%;height:24px;transform-origin:left}@keyframes chart{from{transform:scaleX(0)}to{transform:scaleX(1)}}footer{padding:40px 0;line-height:1.8}a:focus-visible,button:focus-visible,select:focus-visible{outline:2px solid #333;outline-offset:4px}@media(max-width:600px){.pair{grid-template-columns:1fr;gap:24px}.dimensions{gap:12px!important;font-size:12px}.compare-section{scroll-margin-top:160px}}@media(prefers-reduced-motion:reduce){meter{animation:none}.content-enter-active{transition:none}}

.compare-intro {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: clamp(20px, 3vw, 48px);
  align-items: center;
  padding-block: clamp(24px, 2.5vw, 36px);
}
.compare-intro img { display: block; width: 100%; height: auto; mix-blend-mode: multiply; }
@media screen and (prefers-reduced-motion: no-preference) {
  .compare-intro > div, .compare-intro > img {
    animation: compare-open var(--rw-reveal) var(--rw-ease);
  }
  .compare-intro > div { --entry-x: clamp(8px, 1.25vw, 16px); }
  .compare-intro > img { --entry-x: clamp(-16px, -1.25vw, -8px); }
}
@keyframes compare-open {
  from { opacity: .4; transform: translateX(var(--entry-x)); }
}
.compare-intro h1 {
  font-size: clamp(32px, 4.5vw, 58px);
  font-weight: 500;
  line-height: 1.35;
  letter-spacing: -.045em;
  margin: 14px 0 16px;
  text-wrap: balance;
}
.compare-intro p { color: var(--rw-muted); margin: 0; text-wrap: pretty; }
.compare-intro p:first-child, .compare-section>p:first-child { font-size: 12px; letter-spacing: .08em; color: var(--rw-muted); }

.selection-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; min-height: 44px; margin-bottom: 18px; }
.selection-heading h2 { margin: 0; font-size: clamp(24px, 2.2vw, 30px); letter-spacing: -.025em; line-height: 1.5; }
.selection-heading :deep(.save-plan) { margin: 0; flex-direction: row-reverse; }
.selection-heading :deep(.save-plan span:empty) { display: none; }
form { display: grid; grid-template-columns: 1fr 1fr auto; gap: clamp(20px, 3vw, 40px); align-items: end; }
form label { display: flex; align-items: center; gap: 14px; font-size: 14px; color: var(--rw-muted); }
form select { flex: 1; color: var(--rw-ink); font-size: 16px; border-color: #b6b5ad; }
form button { padding-inline: 32px; }
.compare-page .dimensions { justify-content: space-between; padding-block: 10px; }
.compare-page .city-return { padding: 14px 0; gap: 0 20px; }
.compare-section.geography { padding-block: clamp(28px, 3vw, 44px); }
.geography > p:first-child { margin-top: 0; }
.geography .pair { align-items: stretch; }
.geography article { display: flex; flex-direction: column; }
.landscape { display: flex; flex-direction: column; flex: 1; }
.geography .cityscape :deep(.photo-frame) { aspect-ratio: 2.6 / 1; }
.geography .cityscape { margin-bottom: 12px; }
.landscape p { margin: 0; text-wrap: pretty; flex: 1; }
.geography-source {
  margin-top: 16px;
  border-top: 1px solid var(--rw-line);
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 0 12px;
  font-size: 13px;
  color: var(--rw-muted);
}
.geography-source a { padding-block: 11px; min-height: 44px; line-height: 1.7; }
.geography-source time { margin-left: auto; white-space: nowrap; }
@media (max-width: 767px) {
  .compare-intro { grid-template-columns: 1fr; padding: 28px 0 20px; gap: 14px; }
  .compare-intro h1 { font-size: clamp(28px, 9vw, 44px); margin: 10px 0 12px; }
  .compare-intro img { max-width: 410px; justify-self: center; }
  .compare-intro p:last-child { font-size: 15px; }
  .selection-heading { flex-wrap: nowrap; gap: 6px; }
  .selection-heading :deep(.save-plan) { flex-direction: column; align-items: flex-end; max-width: 58%; }
  .selection-heading :deep(.save-plan small) { display: none; }
  .selection-heading :deep(.save-plan a), .selection-heading :deep(.save-plan button) { padding-inline: 10px; font-size: 13px; }
  form label { display: grid; gap: 6px; }
  .compare-page .city-return { font-size: 13px; padding-block: 8px; }
  .city-return>div { gap: 0 14px; }
  .city-return a { font-size: inherit; }
  .geography-source { margin-top: 12px; }
  .geography-source { justify-content: space-between; }
  .geography-source time { margin-left: 0; }
  .geography .cityscape :deep(.photo-frame) { aspect-ratio: 2.1 / 1; }
}
.compare-section{padding-block:var(--rw-section-space);border-color:var(--rw-line)}
.compare-section h2{margin:16px 0 32px;text-wrap:balance}.pair h3{font-weight:500;margin:8px 0 20px}
.missing{font-size:16px;line-height:1.85;color:var(--rw-muted);max-width:28em}
.number{font-size:clamp(32px,4vw,52px);font-weight:500;font-variant-numeric:tabular-nums;line-height:1.4;overflow-wrap:anywhere}
.numeric-observation span{font-size:14px;line-height:1.6;color:var(--rw-muted)}
.pair dl,.pair small{font-size:13px}.pair dl{margin-top:24px;color:var(--rw-muted)}
.pair dt{color:var(--rw-ink)}.pair dd{margin-bottom:16px}.pair article>a{display:inline-block;padding-block:8px;font-size:14px}
.dimensions{border-color:var(--rw-line)}.dimensions a{text-decoration:none;border-bottom:1px solid transparent}
.dimensions a:hover,.dimensions a:focus-visible{border-color:var(--rw-ink)}
meter{height:20px;accent-color:var(--rw-ink)}
meter::-webkit-meter-bar{background:var(--rw-line);border:0;border-radius:999px}
meter::-webkit-meter-optimum-value{background:var(--rw-ink);border-radius:999px}
.compare-section[data-reveal="visible"] meter{animation:chart var(--rw-reveal) var(--rw-ease)}
@media(max-width:600px){.compare-section h2{font-size:28px;margin-bottom:24px}.pair{gap:32px}.pair article+article{border-top:1px solid var(--rw-line);padding-top:24px}.dimensions a{min-height:44px;display:inline-flex;align-items:center}.number{font-size:34px}}
@media(prefers-reduced-motion:reduce){.compare-section[data-reveal="visible"] meter{animation:none}}

@media(max-width:767px){
 form{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
 form label{min-width:0}form select{width:100%;min-width:0;font-size:16px}form button{grid-column:1/-1}
 .compare-page .dimensions{flex-wrap:nowrap;gap:20px!important;overflow-x:auto;padding:8px 4px;scroll-padding-inline:8px;font-size:14px}
 .dimensions a{flex-shrink:0;white-space:nowrap;min-height:44px}
 .compare-section{scroll-margin-top:80px}
 .pair{overflow-wrap:anywhere}
}
</style>
<style>body:has(.compare-page){background:var(--rw-bg)}</style>
