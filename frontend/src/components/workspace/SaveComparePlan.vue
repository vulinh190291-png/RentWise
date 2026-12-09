<script setup lang="ts">
import { ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import { savePlan } from '../../api/personalSpace'

const props = defineProps<{ left: string; right: string }>()
const auth = useAuthStore()
const busy = ref(false)
const message = ref('')
let request: AbortController
watch([() => auth.token, () => props.left, () => props.right], (_, __, cleanup) => {
  request = new AbortController()
  const current = request
  cleanup(() => current.abort())
  busy.value = false
  message.value = ''
}, { immediate: true, flush: 'sync' })

async function save() {
  if (!auth.token || busy.value) return
  const signal = request.signal
  busy.value = true
  message.value = ''
  try {
    await savePlan(props.left, props.right, signal)
    if (!signal.aborted) message.value = '比较方案已保存，可在 My RentWise 中打开。'
  } catch {
    if (!signal.aborted) message.value = '暂时无法确认保存结果，可以重试。'
  } finally {
    if (!signal.aborted) busy.value = false
  }
}
</script>

<template>
  <div class="save-plan">
    <button v-if="auth.token" type="button" :disabled="busy" @click="save">{{ busy ? '正在保存…' : '保存比较方案' }}</button>
    <RouterLink v-else :to="{ name: 'login', query: { redirect: '/compare?left=' + left + '&right=' + right } }">登录后保存比较方案</RouterLink>
    <small>只保留双城选择，再次打开时读取最新资料。个人预算仅用于本页计算。</small>
    <span role="status">{{ message }}</span>
  </div>
</template>

<style scoped>
.save-plan { display: flex; align-items: center; flex-wrap: wrap; gap: 4px 16px; margin: 12px 0 20px; }
.save-plan button, .save-plan a { display: inline-flex; align-items: center; min-height: 44px; padding: 4px 16px; border: 1px solid var(--rw-line); border-radius: 24px; background: transparent; color: var(--rw-ink); font: inherit; font-size: 14px; text-decoration: none; cursor: pointer; }
.save-plan small, .save-plan span { color: var(--rw-muted); font-size: 13px; }
</style>
