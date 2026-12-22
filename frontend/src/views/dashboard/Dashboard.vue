<script setup lang="ts">
import {ElButton,ElProgress,ElSkeleton} from 'element-plus'
import 'element-plus/es/components/button/style/css'
import 'element-plus/es/components/progress/style/css'
import 'element-plus/es/components/skeleton/style/css'
import 'element-plus/es/components/message/style/css'

import {vReveal} from '../../directives/reveal'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import RelatedReading from '../../components/content/RelatedReading.vue'
import {housingStories} from '../../data/housingShowcase'
const studyPhoto = {
  src: '/images/learning-notes.webp',
  width: 1280,
  height: 540,
  alt: '深色桌面上整齐摆放着银色圆珠笔、空白线圈本和手机',
  author: 'dlxmedia.hu',
  source: 'https://unsplash.com/photos/a-notebook-and-a-pen-pakTZIspHO0',
  license: 'Unsplash License',
  licenseUrl: 'https://unsplash.com/license',
  note: '横幅取景，用于个人学习空间页首。',
}
const explorePhoto = housingStories.find(item=>item.id==='courtyard')!
const continueLinks = [
 {key:'explore',label:'EXPLORE / 城市文化',title:'从一座城，读懂一种生活',reason:'八城档案与八篇居住故事，继续观察空间里的日常。',to:'/explore'},
 {key:'living',label:'LIVING / 居住灵感',title:'把生活的细节，留给自己',reason:'从空间、生活方式和已有物件开始阅读。',to:'/living'},
 {key:'compare',label:'COMPARE / 生活图鉴',title:'把两座城，放在一起看',reason:'并列阅读有来源的资料；缺失值不会变成评分。',to:'/compare'},
]
import PersonalLibrary from '../../components/workspace/PersonalLibrary.vue'
import AnswerHistory from '../../components/learning/AnswerHistory.vue'
import LearningFrame from '../../components/learning/LearningFrame.vue'
import {useLearningReceipts} from '../../stores/learningReceipts'
const receiptStore = useLearningReceipts()
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import { getMyProfile, ProfileNotInitializedError } from '../../api/profile'
import { getNextTraining } from '../../api/plan'

import type {
  Difficulty,
  NextTrainingResponse,
  RiskTopic,
  UserProfileResponse,
} from '../../types/api'

const router = useRouter()
const authStore = useAuthStore()

const loading = ref(false)
const dataLoading = ref(true)
const accountUnavailable = ref(false)
const pageHeading = ref<HTMLElement>()

const profile = ref<UserProfileResponse | null>(null)
const recommendation = ref<NextTrainingResponse | null>(null)

const profileError = ref('')
const profileNotInitialized = ref(false)
const recommendationError = ref('')

const topicNames: Record<RiskTopic, string> = {
  DEPOSIT_RETURN: '押金返还',
  EARLY_TERMINATION: '提前退租',
  REPAIR_RESPONSIBILITY: '维修责任',
  COST_BEARING: '费用承担',
  BREACH_LIABILITY: '违约责任',
}

const difficultyNames: Record<Difficulty, string> = {
  EASY: '简单',
  MEDIUM: '中等',
  HARD: '困难',
}

function getErrorMessage(error: unknown) {
  return error instanceof Error
      ? error.message
      : '加载失败，请稍后重试'
}

// 平均掌握度
const averageMastery = computed(() => {
  const topics = profile.value?.topics ?? []

  if (topics.length === 0) return 0

  const total = topics.reduce(
      (sum, item) => sum + item.masteryScore,
      0,
  )

  return Math.round(total / topics.length)
})

// 找出掌握度最低的主题
const weakestTopic = computed(() => {
  const topics = profile.value?.topics ?? []

  return [...topics].sort(
      (a, b) => a.masteryScore - b.masteryScore,
  )[0] ?? null
})

// 获取学习画像和推荐
let disposed = false
onBeforeUnmount(() => { disposed = true })
async function loadLearningData() {
  const owner = authStore.token
  const active = () => !disposed && owner === authStore.token
  if (!owner || !active()) return
  dataLoading.value = true
  profileError.value = ''
  profileNotInitialized.value = false
  recommendationError.value = ''

  profile.value = null
  recommendation.value = null

  try {
    const currentProfile = await getMyProfile()
    if (!active()) return
    profile.value = currentProfile
  } catch (error) {
    if (!active()) return
    profileNotInitialized.value = error instanceof ProfileNotInitializedError
    profileError.value = getErrorMessage(error)
    dataLoading.value = false
    return
  }

  try {
    const next = await getNextTraining()
    if (active()) recommendation.value = next
  } catch (error) {
    if (active()) recommendationError.value = getErrorMessage(error)
  } finally {
    if (active()) dataLoading.value = false
  }
}

async function loadDashboard() {
  const retryFocus = accountUnavailable.value ? document.activeElement : null
  if (loading.value) return
  if (!authStore.user) {
    loading.value = true
    try {
      await authStore.loadCurrentUser()
    } catch {
      // The authenticated HTTP client already redirects a confirmed 401.
      if (authStore.token) accountUnavailable.value = true
      return
    } finally {
      loading.value = false
    }
  }
  if (!authStore.user) return
  const restoreFocus = retryFocus?.tagName === 'BUTTON' && (document.activeElement === retryFocus || document.activeElement === document.body)
  accountUnavailable.value = false
  if (restoreFocus) {
    await nextTick()
    if (document.activeElement === document.body) pageHeading.value?.focus()
  }
  await loadLearningData()
}
onMounted(loadDashboard)

function goDiagnosis() {
  router.push('/diagnosis')
}

function goResults() {
  router.push('/results')
}


</script>

<template>
<LearningFrame :focus="false">
<main class="my-space">
 <section class="space-heading">
  <div>
   <p class="learning-kicker">YOUR PERSONAL SPACE</p>
   <h1 ref="pageHeading" tabindex="-1">My RentWise</h1>
   <p>欢迎回来，{{authStore.user?.username || '学习者'}}。<span>按自己的节奏，把问题看得更清楚。</span></p>
  </div>
  <EditorialPhoto class="space-photo" variant="banner" priority v-bind="studyPhoto"/>
 </section>
 <section v-if="accountUnavailable" class="bento" aria-labelledby="account-status">
  <h2 id="account-status">账号资料暂时无法读取</h2>
  <p role="alert">请检查网络后重试。在确认账号前，个人学习记录不会显示。</p>
  <el-button :loading="loading" @click="loadDashboard">重试读取账号</el-button>
 </section>
 <div v-else class="bento-grid">
  <section v-reveal="0" class="bento stage"><p class="learning-kicker">01 / LEARNING STAGE</p><h2>{{dataLoading ? '正在读取学习状态' : profileNotInitialized ? '从一次诊断开始。' : profile?.topics.length ? '画像已建立，继续练习。' : '等待有效的学习画像。'}}</h2><p>初始诊断 → 能力画像 → 针对训练 → 阶段测评</p><p class="hint">从初始诊断开始，按需进行训练与阶段测评。</p><div class="actions"><el-button type="primary" @click="goDiagnosis">开始学习诊断</el-button><el-button @click="goResults">查看完整学习画像</el-button></div></section>
  <section v-reveal="1" class="bento overview"><p class="learning-kicker">02 / AT A GLANCE</p><template v-if="profile?.topics.length && !dataLoading"><strong class="big-number">{{averageMastery}}<small>%</small></strong><p>当前主题平均掌握度 · 已返回 {{profile.topics.length}} 个主题</p><p class="hint">来自当前画像，不是本次答题正确率。</p></template><p v-else>{{dataLoading ? '读取中…' : '暂无可展示的能力数值'}}</p></section>
  <section v-reveal="2" class="bento profile-panel" :aria-busy="dataLoading || loading"><p class="learning-kicker">03 / YOUR PROFILE</p><h2>知识主题掌握度</h2><el-skeleton v-if="dataLoading || loading" :rows="5" animated/>
   <template v-else-if="profile?.topics.length"><div v-for="item in profile.topics" :key="item.topic" class="topic-row"><div class="topic-header"><span>{{item.topicName || topicNames[item.topic]}}</span><strong>{{item.masteryScore}}%</strong></div><el-progress :percentage="item.masteryScore" :show-text="false" :stroke-width="8"/></div><p class="hint">掌握度由后端根据学习记录计算，不等于单次正确率。</p></template>
   <div v-else role="status"><h3>{{profileNotInitialized ? '尚无学习画像' : profile ? '暂无主题数据' : '学习画像加载失败'}}</h3><p>{{profileError || '当前响应没有可展示的知识主题，请稍后重新读取。'}}</p><el-button v-if="profileNotInitialized" type="primary" @click="goDiagnosis">前往学习诊断</el-button><el-button @click="loadLearningData" :loading="dataLoading">重新加载</el-button></div>
  </section>
  <section v-reveal="2" class="bento next-task"><p class="learning-kicker">04 / NEXT STEP</p><h2>下一步学习建议</h2><el-skeleton v-if="dataLoading" :rows="3" animated/><template v-else-if="recommendation"><p class="task-topic">{{topicNames[recommendation.topic]}}</p><p>{{difficultyNames[recommendation.difficulty]}}难度 · {{recommendation.reason}}</p><el-button type="primary" @click="router.push('/training')">开始自适应训练</el-button></template><template v-else><p v-if="weakestTopic">当前薄弱主题：{{weakestTopic.topicName}}</p><p>{{profileNotInitialized ? '先完成初始诊断，再获取针对性推荐。' : recommendationError || '暂无训练推荐'}}</p><el-button @click="goResults">查看推荐训练详情</el-button></template><div class="assessment-entry"><h3>阶段测评</h3><p>回顾五个知识主题，看看哪些问题还值得再练习。</p><el-button @click="router.push('/assessment')">开始阶段测评</el-button></div></section>
  <section v-reveal="2" class="bento receipt-panel"><p class="learning-kicker">05 / THIS VISIT</p><h2>本次访问已确认的提交</h2><p class="hint">仅展示本次访问最近20次已确认的提交；刷新或退出后清空，不是完整学习历史。</p><ul v-if="receiptStore.receipts.length" class="receipt-list"><li v-for="receipt in receiptStore.receipts" :key="receipt.kind+receipt.id"><strong>{{receipt.kind}} · {{receipt.count}} 题</strong><span>{{receipt.detail}}</span><small>{{receipt.kind==='训练' ? '答题' : '会话'}}编号 {{receipt.id}}</small></li></ul><p v-else class="receipt-empty">本次访问暂无已确认的提交。可在下方查看已保存的答题历史。</p></section>
 </div>
<AnswerHistory v-if="authStore.user" :key="authStore.user.id"/>
<PersonalLibrary v-if="authStore.user && authStore.token && !accountUnavailable" :key="authStore.token"/>
<RelatedReading :items="continueLinks" :photo="explorePhoto" title="继续探索，看看生活的另一面。"/>
</main>
</LearningFrame>
</template>
<style scoped>
.my-space{width:min(var(--rw-container),calc(100% - 80px));margin:auto;padding:36px 0 72px}
.space-heading,.bento-grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px}
.space-heading{align-items:center;margin-bottom:24px}
.space-heading>div{grid-column:span 8;overflow-wrap:anywhere}
.space-photo{grid-column:span 4}
.space-photo :deep(.photo-frame){aspect-ratio:var(--photo-ratio);max-height:none}
.space-heading h1{font-size:clamp(38px,4.5vw,64px);font-weight:500;letter-spacing:-.05em;margin:16px 0}.space-heading p{max-width:580px;text-wrap:balance}
.bento{min-width:0;border:1px solid var(--rw-line);border-radius:24px;background:var(--rw-surface);padding:32px;}.bento:nth-child(2){animation-delay:40ms}.bento:nth-child(3){animation-delay:80ms}.bento:nth-child(4){animation-delay:120ms}.bento:nth-child(5){animation-delay:160ms}.stage{grid-column:span 8;background:var(--learn-sage-light)}.overview{grid-column:span 4}.profile-panel{grid-column:span 7}.next-task{grid-column:span 5}.receipt-panel{grid-column:1/-1}.bento h2{font-size:26px;font-weight:500;line-height:1.5;margin:14px 0 20px}.big-number{font-size:72px;font-weight:450;letter-spacing:-.06em}.big-number small{font-size:22px;margin-left:6px}.task-topic{font-size:24px}.assessment-entry{border-top:1px solid var(--rw-line);margin-top:32px;padding-top:20px}.receipt-list{list-style:none;margin:24px 0 0;padding:0}.receipt-list li{display:grid;grid-template-columns:140px 1fr auto;gap:20px;padding:20px 0;border-top:1px solid var(--rw-line);line-height:1.8}.receipt-list small{color:var(--rw-muted)}.receipt-empty{padding:20px 0;border-top:1px solid var(--rw-line)}@media(max-width:767px){.my-space{width:calc(100% - 40px);padding:32px 0 40px}.space-heading{display:block}.space-photo{margin-top:16px}.bento-grid{display:block}.bento{padding:24px;margin-bottom:16px}.big-number{font-size:56px}.receipt-list li{display:flex;flex-direction:column;gap:6px}}

.space-heading h1{text-wrap:balance}.big-number{font-variant-numeric:tabular-nums;font-size:clamp(56px,5.5vw,80px);font-weight:450;line-height:1.2}
.overview p{max-width:24em;color:var(--rw-muted)}.topic-header strong{font-variant-numeric:tabular-nums;font-weight:500}
.stage h2{max-width:22em}.receipt-panel{background:transparent}.receipt-empty{color:var(--rw-muted)}
@media(max-width:767px){.bento{padding:24px 20px}.space-heading{margin-bottom:12px}.space-heading p span{display:block}.bento h2{font-size:24px}.stage h2+p{font-size:15px;text-wrap:balance}}

</style>
