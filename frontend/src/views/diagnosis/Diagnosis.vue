
<script setup lang="ts">
import {ElAlert,ElButton,ElCard,ElDivider,ElProgress,ElResult,ElTag} from 'element-plus'
import 'element-plus/es/components/alert/style/css'
import 'element-plus/es/components/button/style/css'
import 'element-plus/es/components/card/style/css'
import 'element-plus/es/components/divider/style/css'
import 'element-plus/es/components/progress/style/css'
import 'element-plus/es/components/result/style/css'
import 'element-plus/es/components/tag/style/css'
import 'element-plus/es/components/message/style/css'

import {useLearningReceipts} from '../../stores/learningReceipts'
import {useAuthStore} from '../../stores/auth'
const receiptStore = useLearningReceipts()
const receiptOwner = useAuthStore().token
import { completionNotice, type CompletionNotice } from '../../api/completion'
import LearningFrame from '../../components/learning/LearningFrame.vue'
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { isAxiosError } from 'axios'
import { useRouter } from 'vue-router'

import {
  startDiagnosis,
  submitDiagnosisAnswer,
  finishDiagnosis,
} from '../../api/diagnosis'

import type {
  AnswerResult,
  CaseView,
  DiagnosisCompleteResponse,
  RiskTopic,
} from '../../types/api'

const router = useRouter()

type PageState = 'intro' | 'answering' | 'completed'

const pageState = ref<PageState>('intro')

const starting = ref(false)
const submitting = ref(false)
const finishing = ref(false)

const errorMessage = ref('')
const finishNotice = ref<CompletionNotice | null>(null)

const sessionId = ref<number | null>(null)
const cases = ref<CaseView[]>([])
const currentIndex = ref(0)

const selectedClarify = ref<boolean | null>(null)
const answerResult = ref<AnswerResult | null>(null)
const answerUncertain = ref(false)
const correctCount = ref(0)
const completion = ref<DiagnosisCompleteResponse | null>(null)

// 当前题目
const currentCase = computed(() => {
  return cases.value[currentIndex.value] ?? null
})

// 已经提交的题目数量
const answeredCount = computed(() => {
  if (pageState.value === 'completed') {
    return cases.value.length
  }

  return currentIndex.value + (answerResult.value ? 1 : 0)
})

// 答题进度
const progressPercent = computed(() => {
  if (cases.value.length === 0) return 0

  return Math.round(
      (answeredCount.value / cases.value.length) * 100,
  )
})

// 知识主题中文名称
const topicNames: Record<RiskTopic, string> = {
  DEPOSIT_RETURN: '押金返还',
  EARLY_TERMINATION: '提前退租',
  REPAIR_RESPONSIBILITY: '维修责任',
  COST_BEARING: '费用承担',
  BREACH_LIABILITY: '违约责任',
}

// 难度中文名称
const difficultyNames = {
  EASY: '简单',
  MEDIUM: '中等',
  HARD: '困难',
}

// 获取主题名称
function getTopicName(topic: RiskTopic) {
  return topicNames[topic] ?? topic
}

// 获取难度名称
function getDifficultyName(difficulty: CaseView['difficulty']) {
  return difficultyNames[difficulty]
}

// 获取错误信息
function getErrorMessage(error: unknown): string {
  if (error instanceof Error) {
    return error.message
  }

  return '请求失败，请稍后重试'
}

// 开始诊断
async function handleStart() {
  if (starting.value) return
  correctCount.value = 0
  starting.value = true
  errorMessage.value = ''

  try {
    const response = await startDiagnosis()

    if (response.cases.length !== 10) {
      throw new Error(
          `诊断题目数量异常，预期10道，实际${response.cases.length}道`,
      )
    }

    sessionId.value = response.sessionId
    cases.value = response.cases

    currentIndex.value = 0
    selectedClarify.value = null
    answerResult.value = null
    completion.value = null

    pageState.value = 'answering'

    ElMessage.success('诊断题目加载成功')
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
    ElMessage.error(errorMessage.value)
  } finally {
    starting.value = false
  }
}

// 提交答案
async function handleSubmit() {
  if (
      submitting.value ||
      answerResult.value ||
      sessionId.value === null ||
      currentCase.value === null ||
      selectedClarify.value === null
  ) {
    return
  }

  submitting.value = true
  errorMessage.value = ''

  try {
    const result = await submitDiagnosisAnswer(
        sessionId.value,
        {
          caseId: currentCase.value.caseId,
          selectedClarify: selectedClarify.value,
        },
    )

    if (result.caseId !== currentCase.value.caseId || !Number.isSafeInteger(result.answerId) ||
        result.answerId <= 0 || typeof result.correct !== 'boolean') {
      throw new Error('无法核对本题的提交结果')
    }
    answerUncertain.value = false
    answerResult.value = result
    if (result.correct) {
      correctCount.value++
    }
  } catch (error) {
    const status = isAxiosError(error) ? error.response?.status : undefined
    if (status && status >= 400 && status < 500 && status !== 408) {
      answerUncertain.value = false
      errorMessage.value = status === 409
          ? '提交冲突（409），请确认本题的原始选择后重试。'
          : '本题提交被拒绝（' + status + '），请检查当前会话。'
    } else {
      // The server may have saved the answer. Keep the exact session, question and choice.
      answerUncertain.value = true
      errorMessage.value = '暂时无法确认本题是否提交成功，请在此页用原选择重试。'
    }
  } finally {
    submitting.value = false
  }
}

// 进入下一题，或者完成诊断
async function handleContinue() {
  if (!answerResult.value) return

  if (currentIndex.value < cases.value.length - 1) {
    currentIndex.value++

    selectedClarify.value = null
    answerResult.value = null
    errorMessage.value = ''

    return
  }

  await handleFinish()
}

// 完成诊断
async function handleFinish() {
  if (finishing.value || sessionId.value === null) return

  finishing.value = true
  errorMessage.value = ''

  try {
    completion.value = await finishDiagnosis(sessionId.value)

    receiptStore.record(receiptOwner, {kind:'诊断',id:completion.value.sessionId,count:cases.value.length,detail:'服务端已确认完成诊断'})
    finishNotice.value = null
    pageState.value = 'completed'

    ElMessage.success('诊断完成，学习画像已生成')
  } catch (error) {
    finishNotice.value = completionNotice(error, finishNotice.value?.factsConfirmed)
  } finally {
    finishing.value = false
  }
}

// 返回个人空间
function goDashboard() {
  router.push('/dashboard')
}
</script>

<template>
<LearningFrame label="初始诊断">
  <div class="diagnosis-page">



    <main class="content">

      <!-- 诊断介绍 -->
      <section v-if="pageState === 'intro'">

        <div class="page-title">
          <el-tag type="success">LEARNING DIAGNOSIS</el-tag>

          <h1>租赁风险知识诊断</h1>

          <p>
            通过10道真实租赁场景题，
            了解你对租赁风险知识的掌握情况。
          </p>
        </div>

        <el-card shadow="never" class="intro-card">

          <h2>本次诊断内容</h2>

          <div class="topic-grid">
            <div class="topic-item">
              <span>01</span>
              <strong>押金返还</strong>
            </div>

            <div class="topic-item">
              <span>02</span>
              <strong>提前退租</strong>
            </div>

            <div class="topic-item">
              <span>03</span>
              <strong>维修责任</strong>
            </div>

            <div class="topic-item">
              <span>04</span>
              <strong>费用承担</strong>
            </div>

            <div class="topic-item">
              <span>05</span>
              <strong>违约责任</strong>
            </div>
          </div>

          <el-divider />

          <div class="diagnosis-info">
            <div>
              <strong>10 道</strong>
              <span>诊断题目</span>
            </div>

            <div>
              <strong>5 个</strong>
              <span>知识主题</span>
            </div>

            <div>
              <strong>1 次</strong>
              <span>完整诊断</span>
            </div>
          </div>

          <el-button
              type="primary"
              size="large"
              :loading="starting"
              @click="handleStart"
          >
            开始学习诊断
          </el-button>

        </el-card>

      </section>

      <!-- 正式答题 -->
      <section v-else-if="pageState === 'answering'">

        <div class="question-header">
          <div>
            <el-tag type="success">LEARNING DIAGNOSIS</el-tag>
            <h1>租赁风险知识诊断</h1>
          </div>

          <span class="question-count">
            {{ answeredCount }} / {{ cases.length }}
          </span>
        </div>

        <el-card shadow="never" class="question-card">

          <div class="progress-header">
            <span>答题进度</span>
            <strong>{{ progressPercent }}%</strong>
          </div>

          <el-progress
              :percentage="progressPercent"
              :stroke-width="10"
              :show-text="false"
          />

          <div v-if="currentCase" :key="currentCase.caseId" class="question-content question-enter">

            <div class="question-tags">
              <el-tag type="info">
                {{ getTopicName(currentCase.topic) }}
              </el-tag>

              <el-tag
                  :type="
                  currentCase.difficulty === 'EASY'
                    ? 'success'
                    : currentCase.difficulty === 'MEDIUM'
                      ? 'warning'
                      : 'danger'
                "
              >
                {{ getDifficultyName(currentCase.difficulty) }}
              </el-tag>
            </div>

            <div class="question-number">
              QUESTION {{ currentIndex + 1 }}
            </div>

            <h2>租赁合同条款</h2>

            <div class="clause-box">
              {{ currentCase.clauseText }}
            </div>

            <h3>{{ currentCase.question }}</h3>

            <div class="answer-options" role="group" aria-label="选择条款判断">

              <el-button
                  class="answer-option"
                  :type="selectedClarify === true ? 'primary' : 'default'"
                :aria-pressed="selectedClarify === true"
                  :plain="selectedClarify !== true"
                  :disabled="submitting || !!answerResult || answerUncertain"
                  @click="selectedClarify = true"
              >
                需要进一步澄清
              </el-button>

              <el-button
                  class="answer-option"
                  :type="selectedClarify === false ? 'primary' : 'default'"
                :aria-pressed="selectedClarify === false"
                  :plain="selectedClarify !== false"
                  :disabled="submitting || !!answerResult || answerUncertain"
                  @click="selectedClarify = false"
              >
                不需要进一步澄清
              </el-button>

            </div>

            <!-- 后端答题反馈 -->
            <Transition name="learning-feedback"><el-alert
                v-if="answerResult"
                :title="
                answerResult.correct
                  ? '回答正确'
                  : '回答不正确'
              "
                :type="answerResult.correct ? 'success' : 'error'"
                :closable="false"
                show-icon
                class="answer-feedback"
            /></Transition>

            <el-alert
                v-if="errorMessage"
                :title="errorMessage"
                type="error"
                :closable="false"
                show-icon
                class="answer-feedback"
            />

            <el-alert
                v-if="finishNotice"
                :title="finishNotice.message"
                :description="finishNotice.kind === 'rejected' ? undefined : '请留在本页，使用原提交再次确认。'"
                :type="finishNotice.kind === 'rejected' ? 'error' : 'warning'"
                :closable="false"
                show-icon
            />

            <div class="action-area">

              <el-button
                  v-if="!answerResult"
                  type="primary"
                  size="large"
                  :disabled="selectedClarify === null"
                  :loading="submitting"
                  @click="handleSubmit"
              >
                {{ answerUncertain ? '重试本题提交' : '提交答案' }}
              </el-button>

              <el-button
                  v-else
                  type="primary"
                  size="large"
                  :loading="finishing"
                  @click="handleContinue"
              >
                {{
                  currentIndex === cases.length - 1
                      ? (finishNotice ? '再次确认结果' : '完成诊断')
                      : '下一题'
                }}
              </el-button>

            </div>

          </div>

        </el-card>

      </section>

      <!-- 诊断完成 -->
      <section v-else-if="pageState === 'completed'">

        <el-result
            icon="success"
            title="学习诊断已完成"
            sub-title="10道题目已全部提交，后端已生成你的学习画像和训练计划。"
        >

          <template #extra>

            <div
                v-if="completion"
                class="completion-info"
            >
              <el-tag type="success">
                本次答对 {{ correctCount }} / {{ cases.length }} 题
              </el-tag>
              <el-tag type="success">
                已分析 {{ completion.profile.topics.length }} 个知识主题
              </el-tag>

              <el-tag type="info">
                推荐关注：{{ getTopicName(completion.plan.focusTopic) }}
              </el-tag>
            </div>

            <el-button
                type="primary"
                @click="router.push('/results')"
            >
              查看学习画像
            </el-button>

            <el-button @click="goDashboard">
              返回个人空间
            </el-button>

          </template>

        </el-result>

      </section>

      <el-alert
          v-if="errorMessage && pageState !== 'answering'"
          :title="errorMessage"
          type="error"
          :closable="false"
          show-icon
      />

    </main>
  </div>
</LearningFrame>
</template>
