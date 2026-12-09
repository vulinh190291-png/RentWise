<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { compareCities, type CompareCity } from '../../api/compareCities'
import {
  changeFavorite, clearReadings, listArticles, listPlans, removePlan, removeReading,
  type ArticleList, type ArticleRef, type ArticleType, type ComparePlan, type PersonalPage,
} from '../../api/personalSpace'
import { cityStories } from '../../data/cityStories'
import { livingArticles } from '../../data/living'
import ReadingPreference from './ReadingPreference.vue'

const props = defineProps<{ list: ArticleList | 'compare-plans'; title: string }>()
const route = useRoute()
const router = useRouter()
const filter = computed<ArticleType | ''>(() => route.query.kind === 'story' || route.query.kind === 'living' ? route.query.kind : '')
const page = computed(() => {
  const raw = route.query.p
  return typeof raw === 'string' && /^\d{1,5}$/.test(raw) ? Math.min(Number(raw), 10000) : 0
})
const result = ref<PersonalPage<ArticleRef | ComparePlan>>()
const failure = ref(false)
const updating = ref(false)
const feedback = ref('')
const confirming = ref(false)
const heading = ref<HTMLElement>()
const clearButton = ref<HTMLButtonElement>()
const cancelButton = ref<HTMLButtonElement>()
const cities = ref<CompareCity[]>()
const citiesFailed = ref(false)
const scope = new AbortController()
let listing: AbortController | undefined

async function load() {
  listing?.abort()
  listing = new AbortController()
  const signal = listing.signal
  result.value = undefined
  failure.value = false
  try {
    const data = props.list === 'compare-plans' ? await listPlans(page.value, signal) :
      await listArticles(props.list, page.value, filter.value, signal)
    if (signal.aborted) return
    if (page.value > 0 && !data.items.length && data.total <= page.value * data.size) {
      await choosePage(Math.max(0, Math.ceil(data.total / data.size) - 1))
      return
    }
    result.value = data
  } catch {
    if (!signal.aborted) failure.value = true
  }
}

async function loadCities() {
  citiesFailed.value = false
  try {
    const data = await compareCities(AbortSignal.any([scope.signal, AbortSignal.timeout(12000)]))
    if (!scope.signal.aborted) cities.value = data
  } catch {
    if (!scope.signal.aborted) citiesFailed.value = true
  }
}

async function choosePage(n: number, type = filter.value) {
  await router.replace({ path: route.path, query: { ...route.query, p: Math.min(n, 10000) || undefined, kind: type || undefined }, hash: route.hash })
  await nextTick()
  if (!scope.signal.aborted) heading.value?.focus({ preventScroll: true })
}

async function change(action: () => Promise<unknown>, message: string) {
  if (updating.value) return
  updating.value = true
  feedback.value = ''
  try {
    await action()
    if (scope.signal.aborted) return
    confirming.value = false
    feedback.value = message
    await load()
    if (!scope.signal.aborted) heading.value?.focus({ preventScroll: true })
  } catch {
    if (!scope.signal.aborted) feedback.value = '暂时无法确认操作结果，请重新读取列表。'
  } finally {
    if (!scope.signal.aborted) updating.value = false
  }
}
function erase(item: ArticleRef | ComparePlan) {
  if ('id' in item) return change(() => removePlan(item.id, scope.signal), '已删除比较方案。')
  if (props.list === 'favorites') return change(() => changeFavorite(item.type, item.contentId, false, scope.signal), '已取消收藏。')
  return change(() => removeReading(item.type, item.contentId, scope.signal), '已删除阅读记录。')
}

async function confirmClear(open: boolean) {
  confirming.value = open
  await nextTick()
  if (open) cancelButton.value?.focus()
  else clearButton.value?.focus()
}
function eraseAll() { return change(() => clearReadings(scope.signal), '已清空全部阅读历史。') }

const rows = computed(() => (result.value?.items ?? []).map(item => {
  if ('id' in item) {
    const left = cities.value?.find(city => city.slug === item.left)
    const right = cities.value?.find(city => city.slug === item.right)
    const available = left && right && left.slug !== right.slug
    return {
      item, key: String(item.id), label: (left?.name ?? item.left) + ' ↔ ' + (right?.name ?? item.right),
      to: available ? { path: '/compare', query: { left: left.slug, right: right.slug, from: 'saved' } } : undefined,
      kind: '城市组合', time: item.savedAt,
      unavailable: cities.value ? '城市已不可用，方案暂不可恢复' : '等待确认城市目录',
    }
  }
  const story = item.type === 'story' ? cityStories.find(story => story.id === item.contentId) : undefined
  const living = item.type === 'living' ? livingArticles.find(article => article.slug === item.contentId) : undefined
  return {
    item, key: item.type + '/' + item.contentId, label: story?.title ?? living?.title ?? item.contentId,
    to: story ? '/explore/stories/' + story.id : living ? '/living/' + living.slug : undefined,
    kind: item.type === 'story' ? '城市故事' : 'Living 专题', time: item.updatedAt, unavailable: '内容暂不可用',
  }
}))
const format = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })
function localTime(time: string) {
  const ms = Date.parse(time)
  return Number.isFinite(ms) ? format.format(ms) : '时间未留存'
}
const empty = computed(() => {
  if (filter.value && props.list !== 'compare-plans') return '此内容分类暂时没有记录。'
  if (props.list === 'compare-plans') return '还没有保存的比较方案。'
  return props.list === 'favorites' ? '还没有收藏的内容。' : '还没有最近阅读记录。'
})

watch([page, filter], () => { confirming.value = false; feedback.value = ''; void load() }, { immediate: true })
onMounted(() => { if (props.list === 'compare-plans') void loadCities() })
onBeforeUnmount(() => { scope.abort(); listing?.abort() })
</script>

<template>
  <div class="personal-list">
    <h3 ref="heading" tabindex="-1">{{ title }} · 第 {{ page + 1 }} 页</h3>
    <ReadingPreference v-if="list === 'reading-history'" />
    <p v-if="list === 'compare-plans'">打开后按首次保存的顺序显示两座城市，统计资料随来源更新。</p>
    <div v-else class="list-tools">
      <label>内容类型
        <select :value="filter" :disabled="updating" @change="choosePage(0, ($event.target as HTMLSelectElement).value as ArticleType | '')">
          <option value="">全部</option><option value="story">城市故事</option><option value="living">Living 专题</option>
        </select>
      </label>
      <button v-if="list === 'reading-history' && (result?.total || filter) && !confirming" ref="clearButton" type="button"
        :disabled="updating" @click="confirmClear(true)">清空全部阅读历史</button>
    </div>
    <div v-if="confirming" class="list-tools" role="group" aria-label="确认清空">
      <span>删除所有分类的阅读记录？此操作无法撤销。</span>
      <button ref="cancelButton" type="button" :disabled="updating" @click="confirmClear(false)">保留记录</button>
      <button type="button" :disabled="updating" @click="eraseAll">确认清空</button>
    </div>
    <div v-if="citiesFailed" role="status">城市目录暂时无法读取，仍可删除方案。 <button @click="loadCities">重试城市目录</button></div>
    <div v-if="failure" role="alert">列表暂时无法读取。 <button @click="load">重试读取列表</button></div>
    <p v-else-if="!result" role="status">正在读取{{ title }}…</p>
    <div v-else-if="!rows.length" class="empty" role="status">
      <p>{{ empty }}</p>
      <RouterLink v-if="list === 'compare-plans'" to="/compare">去比较城市</RouterLink>
      <template v-else><RouterLink to="/explore">探索城市故事</RouterLink><RouterLink to="/living">浏览 Living 专题</RouterLink></template>
    </div>
    <ul v-else>
      <li v-for="row in rows" :key="row.key">
        <div>
          <small>{{ row.kind }} · <time :datetime="row.time">{{ localTime(row.time) }}</time></small>
          <RouterLink v-if="row.to" :to="row.to">{{ row.label }}</RouterLink>
          <span v-else>{{ row.label }} · {{ row.unavailable }}</span>
        </div>
        <button type="button" :disabled="updating" @click="erase(row.item)">
          {{ list === 'favorites' ? '取消收藏' : list === 'compare-plans' ? '删除方案' : '删除记录' }}<span class="sr">：{{ row.label }}</span>
        </button>
      </li>
    </ul>
    <nav v-if="result && result.total > result.size" aria-label="个人内容分页">
      <button :disabled="page === 0 || updating" @click="choosePage(page - 1)">上一页</button>
      <span>第 {{ page + 1 }} 页</span>
      <button :disabled="page >= 10000 || (page + 1) * result.size >= result.total || updating" @click="choosePage(page + 1)">下一页</button>
    </nav>
    <div role="status">{{ feedback }}
      <button v-if="feedback.includes('重新读取')" @click="load">重新读取列表</button>
    </div>
  </div>
</template>

<style scoped>
.personal-list { max-width: 52rem; padding-top: 20px; overflow-wrap: anywhere; }
h3 { font-size: 18px; font-weight: 500; margin: 0 0 8px; }
p, small { color: var(--rw-muted); line-height: 1.7; }
.list-tools, nav { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 16px; padding-block: 10px; }
label { display: inline-flex; align-items: center; gap: 10px; font-size: 14px; }
ul { list-style: none; margin: 0; padding: 0; }
li { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 0; border-top: 1px solid var(--rw-line); }
li > div { min-width: 0; } li > button { flex-shrink: 0; }
small { display: block; font-size: 12px; }
li a, .empty a { display: inline-flex; align-items: center; min-height: 44px; }
.empty a { margin-right: 16px; } [role="status"], [role="alert"] { font-size: 14px; line-height: 1.6; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
</style>
