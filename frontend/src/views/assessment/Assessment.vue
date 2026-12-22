
<script setup lang="ts">
import {ElAlert,ElButton,ElCard,ElDivider,ElProgress,ElResult,ElStatistic,ElTag} from 'element-plus'
import 'element-plus/es/components/alert/style/css'
import 'element-plus/es/components/button/style/css'
import 'element-plus/es/components/card/style/css'
import 'element-plus/es/components/divider/style/css'
import 'element-plus/es/components/progress/style/css'
import 'element-plus/es/components/result/style/css'
import 'element-plus/es/components/statistic/style/css'
import 'element-plus/es/components/tag/style/css'
import 'element-plus/es/components/message/style/css'

import {useLearningReceipts} from '../../stores/learningReceipts'
import {useAuthStore} from '../../stores/auth'
const receiptStore = useLearningReceipts()
const auth = useAuthStore()
const receiptOwner = auth.token
import { completionNotice, type CompletionNotice } from '../../api/completion'
import LearningFrame from '../../components/learning/LearningFrame.vue'
import AssessmentReport from '../../components/learning/AssessmentReport.vue'
import { computed, ref, shallowRef } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import {
  startAssessment,
  finishAssessment,
} from '../../api/assessment'

import type {
  AssessmentFinishRequest,
  AssessmentResultResponse,
  CaseView,
  RiskTopic,
} from '../../types/api'

const router = useRouter()

type PageState = 'intro' | 'answering' | 'completed'

const pageState = ref<PageState>('intro')
const starting = ref(false)
const submitting = ref(false)
const errorMessage = ref('')
const finishNotice = ref<CompletionNotice | null>(null)

const sessionId = ref<number | null>(null)
const cases = ref<CaseView[]>([])
const currentIndex = ref(0)

// 每道题的选择，null 表示未作答
const answers = ref<(boolean | null)[]>([])

const finishRequest = shallowRef<{ sessionId: number; payload: AssessmentFinishRequest } | null>(null)
const completion = ref<AssessmentResultResponse | null>(null)

const topicNames: Record<RiskTopic, string> = {
  DEPOSIT_RETURN: '押金返还',
  EARLY_TERMINATION: '提前退租',
  REPAIR_RESPONSIBILITY: '维修责任',
  COST_BEARING: '费用承担',
  BREACH_LIABILITY: '违约责任',
}

const currentCase = computed(() => {
  return cases.value[currentIndex.value] ?? null
})

const currentAnswer = computed(() => {
  return answers.value[currentIndex.value] ?? null
})

const answeredCount = computed(() => {
  return answers.value.filter(answer => answer !== null).length
})

const progressPercent = computed(() => {
  if (cases.value.length === 0) return 0

  return Math.round(
      answeredCount.value / cases.value.length * 100,
  )
})

const averageMastery = computed(() => {
  const topics = completion.value?.profile.topics ?? []

  if (topics.length === 0) return 0

  const total = topics.reduce(
      (sum, topic) => sum + topic.masteryScore,
      0,
  )

  return Math.round(total / topics.length)
})

function getErrorMessage(error: unknown): string {
  return error instanceof Error
      ? error.message
      : '请求失败，请稍后重试'
}

async function handleStart() {
  if (starting.value) return

  starting.value = true
  errorMessage.value = ''

  try {
    const response = await startAssessment()

    const topicCount = new Set(
        response.cases.map(item => item.topic),
    ).size

    if (response.cases.length !== 5 || topicCount !== 5) {
      throw new Error('阶段测评题目异常，应覆盖五个不同主题')
    }

    sessionId.value = response.sessionId
    cases.value = response.cases
    answers.value = Array(response.cases.length).fill(null)

    currentIndex.value = 0
    completion.value = null
    pageState.value = 'answering'

    ElMessage.success('阶段测评已开始')
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
    ElMessage.error(errorMessage.value)
  } finally {
    starting.value = false
  }
}

function chooseAnswer(value: boolean) {
  if (finishRequest.value || submitting.value || pageState.value !== 'answering') return

  answers.value[currentIndex.value] = value
}

function handlePrevious() {
  if (finishRequest.value || submitting.value || currentIndex.value === 0) return

  currentIndex.value--
  errorMessage.value = ''
}

async function handleNext() {
  if (submitting.value || currentAnswer.value === null) return

  if (currentIndex.value < cases.value.length - 1) {
    currentIndex.value++
    errorMessage.value = ''
    return
  }

  await handleFinish()
}

async function handleFinish() {
  if (submitting.value || sessionId.value === null) return

  if (
      cases.value.length !== 5 ||
      answers.value.length !== cases.value.length ||
      answers.value.some(answer => answer === null)
  ) {
    ElMessage.warning('请先完成全部五道测评题')
    return
  }

  submitting.value = true
  errorMessage.value = ''

  try {
    finishRequest.value ??= {
      sessionId: sessionId.value,
      payload: {
        answers: cases.value.map((item, index) => ({
          caseId: item.caseId,
          selectedClarify: answers.value[index] as boolean,
        })),
      },
    }
    completion.value = await finishAssessment(finishRequest.value.sessionId, finishRequest.value.payload)
    finishRequest.value = null

    receiptStore.record(receiptOwner, {kind:'测评',id:completion.value.sessionId,count:cases.value.length,detail:'服务端已确认完成测评'})
    finishNotice.value = null
    pageState.value = 'completed'
    ElMessage.success('阶段测评完成，学习画像已更新')
  } catch (error) {
    finishNotice.value = completionNotice(error, finishNotice.value?.factsConfirmed)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
<LearningFrame label="阶段测评">
  <div class="assessment-page">


    <main class="content">
      <div class="page-heading">
        <el-tag type="primary">ASSESSMENT</el-tag>
        <h1>阶段学习测评</h1>
        <p>通过五道主题测评题，检验当前的租赁风险识别能力。</p>
      </div>

      <!-- 测评介绍 -->
      <el-card
          v-if="pageState === 'intro'"
          class="panel"
          shadow="never"
      >
        <h2>测评说明</h2>

        <p>
          本次测评共 5 道题，分别覆盖押金返还、
          提前退租、维修责任、费用承担和违约责任。
        </p>

        <p>
          每道题需要判断合同条款是否值得进一步澄清。
          五道题完成后统一提交。
        </p>

        <el-alert
            title="测评结果将参与学习画像计算"
            description="提交成功后，后端会更新你的主题掌握度与后续训练推荐。"
            type="info"
            :closable="false"
            show-icon
        />

        <el-alert
            v-if="errorMessage"
            class="message"
            title="暂时无法开始测评"
            :description="errorMessage"
            type="warning"
            :closable="false"
        />

        <div class="actions">
          <el-button
              type="primary"
              size="large"
              :loading="starting"
              @click="handleStart"
          >
            开始五题测评
          </el-button>

          <el-button @click="router.push('/diagnosis')">
            前往初始诊断
          </el-button>
        </div>
      </el-card>

      <!-- 正式答题 -->
      <template v-else-if="pageState === 'answering' && currentCase">
        <el-card class="panel" shadow="never">
          <div class="progress-heading">
            <strong>
              第 {{ currentIndex + 1 }} / {{ cases.length }} 题
            </strong>

            <span>已作答 {{ answeredCount }} 题</span>
          </div>

          <el-progress
              :percentage="progressPercent"
              :stroke-width="10"
          />

          <div class="topic">
            <el-tag>
              {{ topicNames[currentCase.topic] }}
            </el-tag>

            <el-tag type="info">
              阶段测评
            </el-tag>
          </div>

          <h2>租赁合同条款</h2>

          <div class="clause-box question-enter" :key="currentCase.caseId">
            {{ currentCase.clauseText }}
          </div>

          <h3 class="question">
            {{ currentCase.question }}
          </h3>

          <div class="answer-options" role="group" aria-label="选择条款判断">
            <el-button
                :type="currentAnswer === true ? 'primary' : 'default'"
                :aria-pressed="currentAnswer === true"
                :disabled="submitting || !!finishRequest"
                @click="chooseAnswer(true)"
            >
              需要进一步澄清
            </el-button>

            <el-button
                :type="currentAnswer === false ? 'primary' : 'default'"
                :aria-pressed="currentAnswer === false"
                :disabled="submitting || !!finishRequest"
                @click="chooseAnswer(false)"
            >
              不需要进一步澄清
            </el-button>
          </div>

          <el-alert
              v-if="errorMessage"
              class="message"
              :title="errorMessage"
              type="error"
              :closable="false"
          />

          <el-alert
              v-if="finishNotice"
              :title="finishNotice.message"
              :description="finishNotice.kind === 'rejected' ? undefined : '请留在本页，使用原提交再次确认。'"
              :type="finishNotice.kind === 'rejected' ? 'error' : 'warning'"
              :closable="false"
              show-icon
          />

          <div class="actions">
            <el-button
                :disabled="currentIndex === 0 || submitting || !!finishRequest"
                @click="handlePrevious"
            >
              上一题
            </el-button>

            <el-button
                type="primary"
                :loading="submitting"
                :disabled="currentAnswer === null"
                @click="handleNext"
            >
              {{
                currentIndex === cases.length - 1
                    ? (finishNotice ? '再次确认结果' : '提交全部答案')
                    : '下一题'
              }}
            </el-button>
          </div>
        </el-card>
      </template>

      <!-- 测评完成 -->
      <el-card
          v-else-if="pageState === 'completed' && completion"
          class="panel"
          shadow="never"
      >
        <el-result
            icon="success"
            title="阶段测评完成"
            sub-title="五个主题的答题记录已提交，学习画像已更新。"
        />

        <div class="summary">
          <el-statistic
              title="完成题数"
              :value="cases.length"
              suffix="题"
          />

          <el-statistic
              title="当前平均掌握度"
              :value="averageMastery"
              suffix="%"
          />
        </div>

        <h3>更新后的主题掌握度</h3>

        <div
            v-for="item in completion.profile.topics"
            :key="item.topic"
            class="mastery-row"
        >
          <div class="mastery-label">
            <span>{{ item.topicName }}</span>
            <strong>{{ item.masteryScore }}%</strong>
          </div>

          <el-progress
              :percentage="item.masteryScore"
              :stroke-width="10"
              :show-text="false"
          />
        </div>

        <AssessmentReport v-if="receiptOwner === auth.token" :key="completion.sessionId" :session-id="completion.sessionId" />

        <el-divider />

        <h3>下一步训练建议</h3>

        <p>
          推荐主题：
          <strong>
            {{ topicNames[completion.nextTraining.topic] }}
          </strong>
        </p>

        <p>
          {{ completion.nextTraining.reason }}
        </p>

        <div class="actions">
          <el-button @click="router.push('/results')">
            查看学习画像
          </el-button>

          <el-button
              type="primary"
              @click="router.push('/training')"
          >
            继续自适应训练
          </el-button>
        </div>

        <p class="note">
          当前展示的是综合学习掌握度，不等于本次五题的正确率。
        </p>
      </el-card>
    </main>
  </div>
</LearningFrame>
</template>
