<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, useId, watch } from 'vue'
import { requestReport } from '../../api/assessmentReport'
import { useAuthStore } from '../../stores/auth'

const { sessionId } = defineProps<{ sessionId: number }>()
const auth = useAuthStore()
const owner = auth.token
const contentId = useId()
const expanded = ref(false)
const inactive = ref(false)
const busy = ref<'GET' | 'POST'>()
const result = shallowRef<Awaited<ReturnType<typeof requestReport>>>()
const controller = new AbortController()
const messages = {
  empty: '暂未查到已归档的报告。保存后可在学习历史中查看本次测评时的五主题画像。',
  missing: '未找到这次测评，请从自己的学习历史重新进入。',
  saved: '报告已归档，保留本次测评完成时的五主题画像。',
  pending: '正在确认保存结果，请稍后重新查询报告。',
  syncing: '画像正在同步，请稍后重新查询报告。',
  conflict: '无法取得本次测评对应的画像版本，不能保存这份报告。',
  disabled: '当前环境未开放测评报告归档。答题记录仍可在学习历史中查看。',
  forbidden: '当前账号无权查看这份报告。',
  unavailable: '暂时无法查询报告，请稍后重试。',
  unknown: '暂时无法确认保存结果，请先重新查询报告。',
}
const sameAccount = () => owner && auth.token === owner && sessionStorage.getItem('rentwise_access_token') === owner
const visible = computed(() => !inactive.value && owner && auth.token === owner &&
  Number.isSafeInteger(sessionId) && sessionId > 0)

function dispose() {
  controller.abort()
  inactive.value = true
  result.value = undefined
}
watch(() => auth.token, dispose, { flush: 'sync' })
onBeforeUnmount(dispose)

async function query(method: 'GET' | 'POST') {
  if (!visible.value || busy.value || (method === 'POST' && result.value?.status !== 'empty')) return
  if (!sameAccount()) return dispose()
  const id = sessionId
  busy.value = method
  const response = await requestReport(id, method, controller.signal)
  if (controller.signal.aborted || !sameAccount() || sessionId !== id) return dispose()
  result.value = response
  busy.value = undefined
}

function toggle() {
  expanded.value = !expanded.value
  result.value = undefined
  if (expanded.value) void query('GET')
}
</script>

<template>
  <section v-if="visible" class="report" aria-label="阶段测评报告">
    <button type="button" :aria-expanded="expanded" :aria-controls="contentId" @click="toggle">
      {{ expanded ? '收起测评报告' : '查看测评报告' }}
    </button>
    <div v-show="expanded" :id="contentId">
      <p role="status">{{ busy ? (busy === 'POST' ? '正在保存测评报告…' : '正在查询测评报告…') :
        result ? messages[result.status] : '' }}</p>
      <template v-if="result?.status === 'saved'">
        <small>测评 #{{ sessionId }} · 画像版本 {{ result.data.profileRevision }}</small>
        <dl>
          <div v-for="item in result.data.topics" :key="item.topic">
            <dt>{{ item.topicName }}</dt><dd>{{ item.masteryScore }}%</dd>
          </div>
        </dl>
      </template>
      <div v-else-if="result" class="report-actions">
        <button v-if="result.status === 'empty'" type="button" :disabled="!!busy" @click="query('POST')">
          保存测评报告
        </button>
        <button v-if="!['forbidden','conflict','missing'].includes(result.status)"
          type="button" :disabled="!!busy" @click="query('GET')">重新查询报告</button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.report { margin-block: 1.5rem; color: var(--rw-ink); overflow-wrap: anywhere; }
.report p { margin: .8rem 0; line-height: 1.75; }
.report small { color: var(--rw-muted); }
.report-actions { display: flex; gap: .5rem; flex-wrap: wrap; }
button { min-height: 44px; padding: .6rem 1rem; border: 1px solid var(--rw-line); border-radius: 8px;
  background: var(--rw-surface); color: inherit; font: inherit; cursor: pointer; }
button:focus-visible { outline: 2px solid var(--rw-ink); outline-offset: 3px; }
button:disabled { cursor: wait; opacity: .65; }
button[aria-expanded="true"] { background: var(--rw-ink); color: var(--rw-surface); }
dl { margin: .75rem 0 0; }
dl div { display: flex; justify-content: space-between; gap: .75rem; padding-block: .6rem; border-top: 1px solid var(--rw-line); }
dd { margin: 0; font-variant-numeric: tabular-nums; }
</style>
