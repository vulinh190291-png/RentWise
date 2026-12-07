<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { loadCities, type ExploreCity } from '../../data/explore'
import { publicIndex, searchCategories, searchContent, type SearchCategory } from '../../data/publicSearch'
import { useReadingFilters } from '../../router/readingFilters'

const query = ref(''), category = ref<SearchCategory | '全部'>('全部')
const saved = useReadingFilters(() => ({keyword: query.value, category: category.value}))
if (saved) {
  query.value = saved.keyword
  category.value = searchCategories.find(c => c === saved.category) ?? '全部'
}
const cities = ref<ExploreCity[]>([]), state = ref<'loading' | 'failed' | 'ready'>('loading')
const field = ref<HTMLInputElement>()
const entries = computed(() => publicIndex(cities.value))
const results = computed(() => searchContent(entries.value, query.value, category.value))
const controller = new AbortController()
async function load() {
  state.value = 'loading'
  try { cities.value = await loadCities(controller.signal); state.value = 'ready' }
  catch { if (!controller.signal.aborted) state.value = 'failed' }
}
function clear() { query.value = ''; category.value = '全部'; field.value?.focus() }
onMounted(load)
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <main class="site-container library">
    <header><small>RENTWISE / INDEX</small><h1>知识检索</h1><p>按城市、生活专题或租房知识主题，找到想读的内容。</p></header>
    <div role="search">
      <label for="library-query">关键词</label>
      <div class="search-line"><input id="library-query" ref="field" v-model="query" type="search" placeholder="试试「胡同」「居住空间」或「押金」" maxlength="120"/><button type="button" class="site-button" @click="clear">清除</button></div>
      <div class="filters" role="group" aria-label="筛选业务">
        <button v-for="item in ['全部', ...searchCategories] as const" :key="item" class="site-button" :aria-pressed="item === category" @click="category = item">{{item}}</button>
      </div>
    </div>
    <p v-if="state === 'failed'" role="status">城市档案加载失败。其余内容仍可检索。 <button class="site-button" @click="load">重新加载</button></p>
    <p aria-live="polite" aria-atomic="true">{{state === 'loading' ? '正在读取城市档案…' : '找到 ' + results.length + ' 条内容'}}</p>
    <p v-if="!results.length && state !== 'loading'">没有匹配内容，可以更换关键词或清除筛选。</p>
    <ul aria-label="检索结果"><li v-for="item in results" :key="item.path + (item.category === 'Learn' ? '#' + item.title : '')">
      <small>{{item.category}} · {{item.tags[0]}}</small>
      <h2><RouterLink v-if="item.category !== 'Learn'" :to="item.path">{{item.title}}</RouterLink><template v-else>{{item.title}}</template></h2>
      <p>{{item.summary}}</p>
      <RouterLink v-if="item.category === 'Learn'" :to="item.path" :aria-label="item.title + '：前往学习中心'">前往学习中心（需登录） →</RouterLink>
    </li></ul>
  </main>
</template>

<style scoped>
.library{max-width:56rem;margin-block:clamp(2rem,5vw,5rem);color:var(--rw-ink)}
.library h1{font-size:clamp(2.3rem,6vw,4.6rem);line-height:1.1;margin:.3em 0}.library p{color:var(--rw-muted);line-height:1.7}.library header{margin-bottom:2rem}
.library small{font-weight:600;letter-spacing:.1em}.search-line,.filters{display:flex;gap:.5rem;margin-block:.6rem 1rem}.filters{flex-wrap:wrap}.filters [aria-pressed=true]{background:var(--rw-ink);color:var(--rw-surface)}
.search-line input{flex:1;min-width:0;font:inherit;padding:.8em 1em;border:1px solid var(--rw-line);border-radius:var(--rw-radius-sm);background:var(--rw-surface);color:inherit}
.library ul{list-style:none;padding:0}.library li{padding:1.2rem 0;border-top:1px solid var(--rw-line)}.library h2{font-size:1.35rem;margin:.35rem 0}.library a{color:inherit;text-underline-offset:.2em}
</style>
