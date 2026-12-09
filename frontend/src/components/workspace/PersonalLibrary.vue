<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { ArticleList } from '../../api/personalSpace'

const PersonalList = defineAsyncComponent(() => import('./PersonalList.vue'))
const heading = ref<HTMLHeadingElement>()
const route = useRoute()
const router = useRouter()
const sections: { key: ArticleList | 'compare-plans'; title: string }[] = [
  { key: 'favorites', title: '我的收藏' },
  { key: 'reading-history', title: '最近阅读' },
  { key: 'compare-plans', title: '城市比较方案' },
]
const section = computed(() => sections.find(item => item.key === route.query.workspace))
onMounted(() => {
  if (route.hash === '#personal-library' && section.value) heading.value?.focus()
})
function select(key: string) {
  const query = { ...route.query, workspace: section.value?.key === key ? undefined : key, kind: undefined, p: undefined }
  void router.replace({ path: '/dashboard', query, hash: '#personal-library' })
}
</script>

<template>
  <section id="personal-library" class="personal-library" aria-labelledby="library-title">
    <h2 id="library-title" ref="heading" tabindex="-1">个人内容</h2>
    <div class="library-switches" role="group" aria-label="个人内容分类">
      <button v-for="item in sections" :key="item.key" :aria-expanded="section?.key === item.key"
        aria-controls="personal-content" type="button" @click="select(item.key)">{{ item.title }}</button>
    </div>
    <div id="personal-content"><PersonalList v-if="section" :key="section.key" :list="section.key" :title="section.title" /></div>
  </section>
</template>

<style scoped>
.personal-library { margin: 40px 0; padding: 28px 0; border-block: 1px solid var(--rw-line); scroll-margin-top: 88px; }
h2 { margin: 0 0 16px; font-size: clamp(24px, 3vw, 34px); font-weight: 500; }
.library-switches { display: flex; flex-wrap: wrap; gap: 8px; }
.personal-library :deep(button), .personal-library :deep(select) { min-height: 44px; padding: 6px 14px; border: 1px solid var(--rw-line); background: var(--rw-bg); color: var(--rw-ink); border-radius: 6px; font: inherit; font-size: 14px; cursor: pointer; }
.library-switches button { border-radius: 24px; }
.library-switches button[aria-expanded="true"] { background: var(--rw-ink); color: var(--rw-bg); }
.personal-library :deep(button:disabled) { opacity: .58; cursor: default; }
.personal-library :deep(a) { color: var(--rw-ink); text-underline-offset: .2em; }
.personal-library :deep(:focus-visible) { outline: 2px solid var(--rw-ink); outline-offset: 3px; }
</style>
