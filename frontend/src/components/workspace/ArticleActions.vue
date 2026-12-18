<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import { changeFavorite, favoriteState, readingPreference, recordReading, type ArticleType } from '../../api/personalSpace'

const props = defineProps<{ type: ArticleType; contentId: string }>()
const auth = useAuthStore()
const route = useRoute()
const saved = ref<boolean | null>(null)
const busy = ref(false)
const feedback = ref('')
const historyMessage = ref('')
let session: AbortController | undefined

async function loadFavorite() {
  const signal = session?.signal
  if (!signal || signal.aborted || busy.value) return
  busy.value = true
  feedback.value = ''
  try {
    const result = await favoriteState(props.type, props.contentId, signal)
    if (!signal.aborted) saved.value = result.saved
  } catch {
    if (!signal.aborted) feedback.value = '暂时无法读取收藏状态。'
  } finally {
    if (!signal.aborted) busy.value = false
  }
}

async function toggle() {
  if (saved.value === null) return loadFavorite()
  const signal = session?.signal
  if (!signal || signal.aborted || busy.value) return
  busy.value = true
  feedback.value = ''
  try {
    const result = await changeFavorite(props.type, props.contentId, !saved.value, signal)
    if (!signal.aborted) {
      saved.value = result.saved
      feedback.value = result.saved ? '已加入我的收藏。' : '已取消收藏。'
    }
  } catch {
    if (!signal.aborted) {
      saved.value = null
      feedback.value = '暂时无法确认收藏状态，请重新读取。'
    }
  } finally {
    if (!signal.aborted) busy.value = false
  }
}

async function visit(signal: AbortSignal) {
  try {
    const preference = await readingPreference(signal)
    if (preference.enabled && !signal.aborted) await recordReading(props.type, props.contentId, signal)
  } catch {
    if (!signal.aborted) historyMessage.value = '本次阅读记录暂时无法确认。'
  }
}

// Only mounted, published articles reach this point. Rendering or retrying a favorite does not record another visit.
onMounted(() => watch([() => auth.token, () => props.type, () => props.contentId], ([owner], _, cleanup) => {
  const controller = new AbortController()
  session = controller
  cleanup(() => controller.abort())
  saved.value = null
  busy.value = false
  feedback.value = ''
  historyMessage.value = ''
  if (owner) {
    void loadFavorite()
    void visit(controller.signal)
  }
}, { immediate: true, flush: 'sync' }))
</script>

<template>
  <div class="article-actions">
    <RouterLink v-if="!auth.token" :to="{ name: 'login', query: { redirect: route.fullPath } }">登录后收藏</RouterLink>
    <button v-else type="button" :disabled="busy" :aria-pressed="saved ?? undefined" @click="toggle">
      {{ busy ? '正在确认收藏…' : saved === null ? '重试读取收藏' : saved ? '取消收藏' : '收藏本文' }}
    </button>
    <RouterLink v-if="auth.token" class="settings" :to="{ path: '/dashboard', query: { workspace: 'reading-history' }, hash: '#personal-library' }">最近阅读设置</RouterLink>
    <span role="status">{{ feedback }} {{ historyMessage }}</span>
  </div>
</template>

<style scoped>
.article-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 16px; margin-top: 14px; }
.article-actions a, .article-actions button { display: inline-flex; align-items: center; min-height: 44px; padding: 5px 16px; border: 1px solid var(--rw-line); border-radius: 24px; color: var(--rw-ink); background: transparent; font: inherit; font-size: 14px; text-decoration: none; cursor: pointer; }
.article-actions button[aria-pressed="true"] { background: var(--rw-ink); color: var(--rw-bg); }
.article-actions a.settings { border: 0; text-decoration: underline; text-underline-offset: .2em; }
.article-actions span { font-size: 13px; color: var(--rw-muted); }
</style>
