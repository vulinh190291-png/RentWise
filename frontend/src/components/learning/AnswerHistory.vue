<script setup lang="ts">
import {nextTick,onUnmounted,ref} from 'vue'
import {readHistory,readStats,readDetail,type HistoryPage,type HistoryStats,type AnswerDetail,type Source} from '../../api/history'
import type {RiskTopic} from '../../types/api'
import AssessmentReport from './AssessmentReport.vue'
import {useAuthStore} from '../../stores/auth'

const auth=useAuthStore()
const owner=auth.token
const labels:Record<Source,string>={DIAGNOSIS:'诊断',TRAINING:'训练',ASSESSMENT:'测评'}
const topics:Record<RiskTopic,string>={DEPOSIT_RETURN:'押金返还',EARLY_TERMINATION:'提前退租',REPAIR_RESPONSIBILITY:'维修责任',COST_BEARING:'费用承担',BREACH_LIABILITY:'违约责任'}
const source=ref(''),topic=ref(''),correct=ref(''),page=ref(0)
const pageHeading=ref<HTMLHeadingElement>()
const stats=ref<HistoryStats>(),list=ref<HistoryPage>(),details=ref<AnswerDetail>()
const expanded=ref(false),active=ref<number>(),listError=ref(false),statsError=ref(false),detailError=ref(false)
let listReq:AbortController|undefined,detailReq:AbortController|undefined,statsReq:AbortController|undefined
const size=10
const timestamp=new Intl.DateTimeFormat('zh-CN',{dateStyle:'medium',timeStyle:'short'})
function localTime(iso:string){
  const ms=Date.parse(iso)
  return Number.isFinite(ms)?timestamp.format(ms):'时间未留存'
}
function closeDetail(){detailReq?.abort();active.value=undefined;details.value=undefined;detailError.value=false}
async function load(n=0){
  listReq?.abort();closeDetail();list.value=undefined;listError.value=false;page.value=n
  const req=new AbortController();listReq=req
  const params:Record<string,string|number>={page:n,size}
  if(source.value)params.source=source.value
  if(topic.value)params.topic=topic.value
  if(correct.value)params.correct=correct.value
  try{const rows=await readHistory(params,req.signal);if(!req.signal.aborted)list.value=rows}
  catch{if(!req.signal.aborted)listError.value=true}
}
async function summary(){
  statsReq?.abort();statsError.value=false;stats.value=undefined
  const req=new AbortController();statsReq=req
  try{const result=await readStats(req.signal);if(!req.signal.aborted)stats.value=result}
  catch{if(!req.signal.aborted)statsError.value=true}
}
async function changePage(n:number){
  void load(n)
  await nextTick()
  pageHeading.value?.focus()
}
async function detail(id:number){
  closeDetail();active.value=id
  const req=new AbortController();detailReq=req
  try{const result=await readDetail(id,req.signal);if(!req.signal.aborted)details.value=result}
  catch{if(!req.signal.aborted)detailError.value=true}
}
function toggle(){
  expanded.value=!expanded.value
  if(expanded.value){void load();void summary()}
  else {listReq?.abort();statsReq?.abort();closeDetail()}
}
onUnmounted(()=>{listReq?.abort();detailReq?.abort();statsReq?.abort()})
</script>

<template>
<section class="history" aria-labelledby="history-title">
  <p class="learning-kicker">LEARNING JOURNAL</p><h2 id="history-title">我的学习历史</h2>
  <p>按实际提交的答题记录回顾。阅读错题不会新增答题记录，也不会改变学习画像。</p>
  <button type="button" :aria-expanded="expanded" aria-controls="answer-journal" @click="toggle">{{expanded?'收起学习记录':'查看学习记录与错题'}}</button>
  <div v-if="expanded" id="answer-journal">
    <p v-if="stats" class="summary">累计 {{stats.total}} 题 · 正确 {{stats.correct}} 题 · 错误 {{stats.incorrect}} 题 · 答题正确率 {{stats.total?(100*stats.correct/stats.total).toFixed(1)+'%':'暂无'}}</p>
    <p v-else-if="statsError" role="alert">累计统计暂不可用。<button @click="summary">重试统计</button></p><p v-else role="status">正在读取累计统计…</p>
    <div class="filters">
      <label>学习类型<select v-model="source" @change="load()"><option value="">全部类型</option><option v-for="(name,key) in labels" :key="key" :value="key">{{name}}</option></select></label>
      <label>知识主题<select v-model="topic" @change="load()"><option value="">全部主题</option><option v-for="(name,key) in topics" :key="key" :value="key">{{name}}</option></select></label>
      <label>答题结果<select v-model="correct" @change="load()"><option value="">全部结果</option><option value="false">只看错题</option><option value="true">只看答对</option></select></label>
    </div>
    <h3 ref="pageHeading" class="journal-page-title" tabindex="-1">第 {{page+1}} 页答题记录</h3>
    <p v-if="listError" role="alert">学习记录暂时无法读取。<button @click="load(page)">重试记录</button></p>
    <p v-else-if="!list" role="status">正在读取学习记录…</p>
    <template v-else>
      <p v-if="!list.items.length" role="status">没有符合条件的答题记录。</p>
      <ul v-else><li v-for="row in list.items" :key="row.id">
        <div class="fact"><span><strong>{{topics[row.topic]}} · {{labels[row.source]}}</strong><small><time :datetime="row.answeredAt">{{localTime(row.answeredAt)}}</time> · {{row.correct?'答对':'答错'}}</small></span>
          <button :aria-expanded="active===row.id" @click="active===row.id?closeDetail():detail(row.id)">{{active===row.id?'收起详情':row.correct?'查看详情':'复习错题'}}</button></div>
        <div v-if="active===row.id" class="review">
          <template v-if="details"><p><strong>当时的选择</strong> · {{details.selectedClarify==null?'未留存':details.selectedClarify?'需要进一步澄清':'不需要进一步澄清'}}</p>
            <AssessmentReport v-if="owner===auth.token && row.source==='ASSESSMENT' && row.sessionId!=null &&
              details.record.id===row.id && details.record.source===row.source && details.record.sessionId===row.sessionId"
              :key="row.sessionId" :session-id="row.sessionId" />
            <h3>当前题库参考</h3><p>未保存作答时的题目快照。以下内容按现在的题库展示。</p>
            <template v-if="details.currentCase"><blockquote>{{details.currentCase.clauseText}}</blockquote><p>{{details.currentCase.question}}</p><p><strong>解析</strong> · {{details.currentCase.explanation}}</p><p v-if="details.currentCase.followUpQuestion"><strong>建议核对</strong> · {{details.currentCase.followUpQuestion}}</p></template><p v-else>当前题目参考不可用。</p>
          </template>
          <p v-else-if="detailError" role="alert">这条记录的详情暂不可用。<button @click="detail(row.id)">重试详情</button></p><p v-else role="status">正在读取详情…</p>
        </div>
      </li></ul>
      <nav v-if="list.total>size" aria-label="学习记录分页"><button :disabled="page===0" @click="changePage(page-1)">上一页</button><span>第 {{page+1}} 页，共 {{Math.ceil(list.total/size)}} 页</span><button :disabled="page>=10000 || (page+1)*size>=list.total" @click="changePage(page+1)">下一页</button></nav>
    </template>
  </div>
</section>
</template>

<style scoped>
.history{margin:2rem 0;border-block:1px solid var(--rw-line);padding-block:2rem}
h2{font-size:clamp(1.5rem,3vw,2rem);font-weight:500;margin:.6rem 0}
.journal-page-title{width:fit-content;font-size:1rem;margin:1.5rem 0 .5rem;scroll-margin-block-start:5rem}
p,blockquote{line-height:1.75;overflow-wrap:anywhere}.summary{margin-block:1.5rem}
button,select{font:inherit;min-height:44px;color:var(--rw-ink);background:var(--rw-surface);border:1px solid var(--rw-line);border-radius:8px;padding:.45rem .8rem}
button:disabled{opacity:.55}.filters,nav,.fact{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}.filters label{display:grid;gap:.35rem}
ul{list-style:none;padding:0}.fact{justify-content:space-between}.fact small{display:block;color:var(--rw-muted);margin-top:.35rem}
li{border-top:1px solid var(--rw-line);padding:1rem 0}.review{max-width:65ch;margin:1rem 0;padding-left:1rem;border-left:2px solid var(--rw-line)}
</style>
