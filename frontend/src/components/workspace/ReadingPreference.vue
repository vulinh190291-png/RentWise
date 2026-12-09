<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { readingPreference, setReadingPreference } from '../../api/personalSpace'

const request = new AbortController()
const enabled = ref<boolean | null>(null)
const busy = ref(false)
const feedback = ref('')

async function update(value?: boolean) {
  if (busy.value) return
  busy.value = true
  feedback.value = ''
  try {
    const result = value === undefined ? await readingPreference(request.signal) : await setReadingPreference(value, request.signal)
    if (!request.signal.aborted) {
      enabled.value = result.enabled
      if (value !== undefined) feedback.value = result.enabled ? '已开启。' : '已关闭，已有记录可单独清除。'
    }
  } catch {
    if (!request.signal.aborted) {
      enabled.value = null
      feedback.value = '暂时无法确认阅读偏好。'
    }
  } finally {
    if (!request.signal.aborted) busy.value = false
  }
}

onMounted(() => update())
onBeforeUnmount(() => request.abort())
</script>

<template>
  <div class="reading-preference">
    <label><input type="checkbox" :checked="enabled === true" :disabled="busy || enabled === null"
      @change="update(($event.target as HTMLInputElement).checked)">记录最近阅读</label>
    <p>默认关闭。开启后仅记录此账号打开的城市故事和 Living 专题及最近打开时间。</p>
    <span role="status">{{ busy ? '正在确认阅读偏好…' : feedback }}</span>
    <button v-if="enabled === null && !busy" type="button" @click="update()">重试读取偏好</button>
  </div>
</template>

<style scoped>
.reading-preference { padding: 8px 0 18px; border-bottom: 1px solid var(--rw-line); }
label { display: inline-flex; gap: 10px; align-items: center; min-height: 44px; cursor: pointer; }
input { width: 18px; height: 18px; accent-color: var(--rw-ink); }
p, span { margin: 0; font-size: 14px; line-height: 1.7; color: var(--rw-muted); }
</style>
