<template>
  <div class="min-h-screen bg-gray-100">
    <!-- 加载中 -->
    <div v-if="loading" class="flex items-center justify-center min-h-screen">
      <div class="text-center">
        <div class="w-8 h-8 border-2 border-primary-600 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
        <p class="text-sm text-gray-500">问卷加载中...</p>
      </div>
    </div>

    <!-- 问卷已结束 -->
    <div v-else-if="surveyEnded" class="flex items-center justify-center min-h-screen">
      <div class="text-center px-6">
        <div class="text-5xl mb-4">📋</div>
        <h2 class="text-xl font-semibold text-gray-900 mb-2">问卷已结束</h2>
        <p class="text-sm text-gray-500">感谢您的关注，此问卷已停止收集</p>
      </div>
    </div>

    <!-- 密码验证页 -->
    <div v-else-if="needPassword && !passwordVerified" class="flex items-center justify-center min-h-screen">
      <div class="bg-white rounded-xl shadow-lg p-8 w-full max-w-md mx-4">
        <h2 class="text-xl font-semibold text-gray-900 mb-2 text-center">此问卷需要密码访问</h2>
        <p class="text-sm text-gray-500 mb-6 text-center">请输入问卷密码继续</p>
        <div class="space-y-4">
          <input
            v-model="password"
            type="password"
            placeholder="请输入密码"
            class="w-full h-10 px-3 border border-gray-300 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            @keyup.enter="verifyPassword"
          />
          <button
            :disabled="verifying"
            class="w-full h-10 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md active:scale-[0.97] transition-all disabled:opacity-50"
            @click="verifyPassword"
          >
            {{ verifying ? '验证中...' : '确认' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 已填写过 -->
    <div v-else-if="alreadySubmitted" class="flex items-center justify-center min-h-screen">
      <div class="text-center px-6">
        <div class="text-5xl mb-4">✅</div>
        <h2 class="text-xl font-semibold text-gray-900 mb-2">您已填写过此问卷</h2>
        <p class="text-sm text-gray-500">感谢您的参与</p>
      </div>
    </div>

    <!-- 提交失败页 -->
    <div v-else-if="submitFailed" class="flex items-center justify-center min-h-screen">
      <div class="text-center px-6 animate-scale-in">
        <div class="text-5xl mb-4">😕</div>
        <h2 class="text-xl font-semibold text-gray-900 mb-2">提交失败</h2>
        <p class="text-sm text-gray-500 mb-6">{{ submitErrorMsg || '网络异常，请稍后重试' }}</p>
        <button
          class="h-10 px-6 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md active:scale-[0.97] transition-all"
          @click="retrySubmit"
        >
          重新提交
        </button>
      </div>
    </div>

    <!-- 问卷填写主区域 -->
    <div v-else-if="surveyData" class="py-8 px-4">
      <div class="max-w-[640px] mx-auto">
        <!-- 问卷头部 -->
        <div class="bg-white rounded-lg shadow-sm p-6 mb-4 animate-fade-in">
          <h1 class="text-xl font-bold text-gray-900 mb-2">{{ surveyData.title }}</h1>
          <p v-if="surveyData.description" class="text-sm text-gray-500">{{ surveyData.description }}</p>
        </div>

        <!-- 进度条 -->
        <div class="bg-white rounded-lg shadow-sm p-4 mb-4">
          <div class="flex items-center justify-between mb-2">
            <span class="text-xs text-gray-500">填写进度</span>
            <span class="text-xs font-medium text-primary-600">{{ progressPercent }}%</span>
          </div>
          <div class="h-1.5 bg-gray-200 rounded-full overflow-hidden">
            <div
              class="h-full bg-gradient-progress rounded-full transition-all duration-300"
              :style="{ width: `${progressPercent}%` }"
            />
          </div>
        </div>

        <!-- 题目区域 -->
        <div class="space-y-4">
          <div
            v-for="(question, index) in pagedQuestions"
            :key="question.id || index"
            class="bg-white rounded-lg shadow-sm p-6 animate-fade-in"
          >
            <QuestionRenderer
              :question="question"
              :model-value="answers[question.id || `new_${index}`] || null"
              :show-error="validationErrors[question.id || `new_${index}`]"
              @update:model-value="updateAnswer(question.id || `new_${index}`, $event)"
            />
          </div>
        </div>

        <!-- 底部操作栏 -->
        <div class="bg-white rounded-lg shadow-sm p-4 mt-4 flex items-center justify-between">
          <button
            v-if="currentPage > 0"
            class="h-10 px-4 border border-gray-200 rounded-md text-sm text-gray-600 hover:bg-gray-50 transition-colors"
            @click="prevPage"
          >
            上一页
          </button>
          <div v-else />

          <button
            v-if="currentPage < totalPages - 1"
            class="h-10 px-6 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md active:scale-[0.97] transition-all"
            @click="nextPage"
          >
            下一页
          </button>
          <button
            v-else
            :disabled="submitting"
            class="h-10 px-6 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md active:scale-[0.97] transition-all disabled:opacity-50"
            @click="handleSubmit"
          >
            {{ submitting ? '提交中...' : '提交' }}
          </button>
        </div>

        <!-- 隐私声明 -->
        <p class="text-center text-xs text-gray-400 mt-4">
          提交即表示您同意我们的隐私政策
        </p>
      </div>
    </div>

    <!-- 感谢页 -->
    <div v-else-if="submitted" class="flex items-center justify-center min-h-screen">
      <div class="text-center px-6 animate-scale-in">
        <div class="text-6xl mb-4">🎉</div>
        <h2 class="text-2xl font-bold text-gray-900 mb-2">提交成功</h2>
        <p class="text-sm text-gray-500">
          {{ thankYouMessage || '感谢您的参与！' }}
        </p>
        <a
          v-if="redirectUrl"
          :href="redirectUrl"
          class="inline-block mt-4 h-10 px-6 bg-gradient-primary text-white rounded-md text-sm font-medium leading-10"
        >
          继续前往
        </a>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { surveyApi, type PublicSurvey } from '@/api/survey'
import { showToast } from '@/api/request'
import QuestionRenderer from '@/components/QuestionRenderer.vue'

const route = useRoute()
const shareCode = route.params.shareCode as string

// 状态
const loading = ref(true)
const surveyData = ref<PublicSurvey | null>(null)
const surveyEnded = ref(false)
const needPassword = ref(false)
const passwordVerified = ref(false)
const alreadySubmitted = ref(false)
const submitted = ref(false)
const submitting = ref(false)
const verifying = ref(false)
const submitFailed = ref(false)
const submitErrorMsg = ref('')

// 填写数据
const password = ref('')
const answers = ref<Record<string, string | string[] | number>>({})
const validationErrors = ref<Record<string, boolean>>({})
const currentPage = ref(0)
const questionsPerPage = 5
const thankYouMessage = ref('')
const redirectUrl = ref<string | null>(null)
const startTime = ref(Date.now())

// 分页后的题目
const pagedQuestions = computed(() => {
  if (!surveyData.value) return []
  const start = currentPage.value * questionsPerPage
  return surveyData.value.questions.slice(start, start + questionsPerPage)
})

// 总页数
const totalPages = computed(() => {
  if (!surveyData.value) return 0
  return Math.ceil(surveyData.value.questions.length / questionsPerPage)
})

// 进度百分比
const progressPercent = computed(() => {
  if (!surveyData.value || surveyData.value.questions.length === 0) return 0
  const answered = surveyData.value.questions.filter(
    q => answers.value[q.id || ''] !== undefined && answers.value[q.id || ''] !== ''
  ).length
  return Math.round((answered / surveyData.value.questions.length) * 100)
})

// 加载问卷
onMounted(async () => {
  try {
    const res = await surveyApi.getPublicSurvey(shareCode)
    surveyData.value = res.data
    needPassword.value = res.data.has_password
    startTime.value = Date.now()
  } catch (error: unknown) {
    const err = error as { response?: { data?: { code?: number } } }
    if (err.response?.data?.code === 40003) {
      surveyEnded.value = true
    } else if (err.response?.data?.code === 40901) {
      alreadySubmitted.value = true
    }
  } finally {
    loading.value = false
  }
})

// 密码验证
async function verifyPassword() {
  if (!password.value) return
  verifying.value = true
  try {
    const res = await surveyApi.verifyPassword(shareCode, password.value)
    surveyData.value = res.data.survey
    passwordVerified.value = true
  } catch {
    showToast('密码错误', 'error')
  } finally {
    verifying.value = false
  }
}

// 更新答案
function updateAnswer(questionId: string, value: string | string[] | number) {
  answers.value[questionId] = value
  // 清除校验错误
  if (validationErrors.value[questionId]) {
    delete validationErrors.value[questionId]
  }
}

// 上一页
function prevPage() {
  if (currentPage.value > 0) {
    currentPage.value--
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

// 下一页
function nextPage() {
  if (validateCurrentPage()) {
    currentPage.value++
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

// 校验当前页
function validateCurrentPage(): boolean {
  if (!surveyData.value) return false
  const start = currentPage.value * questionsPerPage
  const pageQuestions = surveyData.value.questions.slice(start, start + questionsPerPage)
  let valid = true

  pageQuestions.forEach(q => {
    const qid = q.id || ''
    if (q.required) {
      const answer = answers.value[qid]
      if (answer === undefined || answer === '' || (Array.isArray(answer) && answer.length === 0)) {
        validationErrors.value[qid] = true
        valid = false
      }
    }
  })

  if (!valid) {
    showToast('请完成所有必填项', 'warning')
  }
  return valid
}

// 提交
async function handleSubmit() {
  // 校验所有必填题
  if (!validateAll()) {
    showToast('请完成所有必填项', 'warning')
    return
  }

  submitting.value = true
  const duration = Math.round((Date.now() - startTime.value) / 1000)

  try {
    const res = await surveyApi.submitSurvey(shareCode, {
      answers: Object.entries(answers.value).map(([question_id, value]) => ({
        question_id,
        value,
      })),
      duration_seconds: duration,
      password: needPassword.value ? password.value : undefined,
    })

    submitted.value = true
    surveyData.value = null
    thankYouMessage.value = res.data.thank_you_message
    redirectUrl.value = res.data.redirect_url
  } catch (error: unknown) {
    const err = error as { response?: { data?: { code?: number; message?: string; detail?: { code?: number; message?: string } } } }
    const errorCode = err.response?.data?.code ?? err.response?.data?.detail?.code
    const errorMsg = err.response?.data?.message ?? err.response?.data?.detail?.message ?? ''
    if (errorCode === 40901) {
      alreadySubmitted.value = true
    } else {
      submitFailed.value = true
      submitErrorMsg.value = errorMsg || '请勿重复提交'
    }
  } finally {
    submitting.value = false
  }
}

// 校验所有题目
function validateAll(): boolean {
  if (!surveyData.value) return false
  let valid = true
  validationErrors.value = {}

  surveyData.value.questions.forEach(q => {
    const qid = q.id || ''
    if (q.required) {
      const answer = answers.value[qid]
      if (answer === undefined || answer === '' || (Array.isArray(answer) && answer.length === 0)) {
        validationErrors.value[qid] = true
        valid = false
      }
    }
  })

  return valid
}

// 重新提交
function retrySubmit() {
  submitFailed.value = false
  submitErrorMsg.value = ''
}
</script>
