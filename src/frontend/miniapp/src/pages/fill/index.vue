<template>
  <view class="page">
    <!-- 加载中 -->
    <view class="loading" v-if="loading">
      <view class="loading-text">问卷加载中...</view>
    </view>

    <!-- 问卷已结束 -->
    <view class="ended-state" v-else-if="surveyEnded">
      <view class="ended-icon">📋</view>
      <view class="ended-text">问卷已结束</view>
      <view class="ended-hint">感谢您的关注</view>
    </view>

    <!-- 密码验证 -->
    <view class="password-page" v-else-if="needPassword && !passwordVerified">
      <view class="password-title">此问卷需要密码访问</view>
      <input
        class="password-input"
        v-model="password"
        type="safe-password"
        placeholder="请输入密码"
        @confirm="verifyPassword"
      />
      <button class="password-btn" @tap="verifyPassword">确认</button>
    </view>

    <!-- 填写页 -->
    <view v-else-if="survey" class="fill-page">
      <!-- 问卷头部 -->
      <view class="survey-header">
        <view class="survey-title">{{ survey.title }}</view>
        <view class="survey-desc" v-if="survey.description">{{ survey.description }}</view>
      </view>

      <!-- 进度条 -->
      <view class="progress-bar">
        <view class="progress-track">
          <view class="progress-fill" :style="{ width: progressPercent + '%' }" />
        </view>
        <view class="progress-text">{{ progressPercent }}%</view>
      </view>

      <!-- 当前题目 -->
      <view class="question-card" v-if="currentQuestion">
        <view class="question-title">
          <text class="question-number">{{ currentIndex + 1 }}.</text>
          <text>{{ currentQuestion.title }}</text>
          <text class="required-mark" v-if="currentQuestion.required">*</text>
        </view>

        <!-- 单选题 -->
        <view v-if="currentQuestion.question_type === 'radio'" class="options">
          <view
            v-for="option in currentQuestion.options"
            :key="option.id"
            :class="['option-item', answers[currentQuestion.id] === option.id ? 'option-active' : '']"
            @tap="selectRadio(option.id)"
          >
            <view :class="['radio-circle', answers[currentQuestion.id] === option.id ? 'radio-active' : '']" />
            <text>{{ option.content }}</text>
          </view>
        </view>

        <!-- 多选题 -->
        <view v-if="currentQuestion.question_type === 'checkbox'" class="options">
          <view
            v-for="option in currentQuestion.options"
            :key="option.id"
            :class="['option-item', (answers[currentQuestion.id] || []).includes(option.id) ? 'option-active' : '']"
            @tap="toggleCheckbox(option.id)"
          >
            <view :class="['checkbox-box', (answers[currentQuestion.id] || []).includes(option.id) ? 'checkbox-active' : '']" />
            <text>{{ option.content }}</text>
          </view>
        </view>

        <!-- 填空题 -->
        <textarea
          v-if="currentQuestion.question_type === 'text'"
          class="text-input"
          v-model="textValue"
          placeholder="请输入您的答案"
          :maxlength="500"
        />

        <!-- 评分题 -->
        <view v-if="currentQuestion.question_type === 'rating'" class="rating-group">
          <view
            v-for="n in 5"
            :key="n"
            :class="['rating-star', (answers[currentQuestion.id] || 0) >= n ? 'star-active' : '']"
            @tap="selectRating(n)"
          >
            ★
          </view>
        </view>

        <!-- 下拉选择 -->
        <picker
          v-if="currentQuestion.question_type === 'select'"
          :range="currentQuestion.options.map(o => o.content)"
          @change="selectPicker($event)"
        >
          <view class="picker-display">
            {{ getPickerDisplay() || '请选择' }}
          </view>
        </picker>

        <!-- 校验提示 -->
        <view class="error-tip" v-if="showError">请完成此题后再继续</view>
      </view>

      <!-- 底部操作 -->
      <view class="actions">
        <button
          class="action-btn btn-prev"
          v-if="currentIndex > 0"
          @tap="prevQuestion"
        >
          上一题
        </button>
        <view v-else />
        <button
          v-if="currentIndex < (survey?.questions.length || 0) - 1"
          class="action-btn btn-next"
          @tap="nextQuestion"
        >
          下一题
        </button>
        <button
          v-else
          class="action-btn btn-submit"
          :disabled="submitting"
          @tap="handleSubmit"
        >
          {{ submitting ? '提交中...' : '提交' }}
        </button>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import Taro, { useRouter } from '@tarojs/taro'
import { surveyApi, type PublicSurvey } from '../../api/survey'

const router = useRouter()
const params = router.params
const shareCode = params.shareCode as string

const loading = ref(true)
const surveyEnded = ref(false)
const needPassword = ref(false)
const passwordVerified = ref(false)
const survey = ref<PublicSurvey | null>(null)
const password = ref('')
const currentIndex = ref(0)
const answers = ref<Record<string, string | string[] | number>>({})
const textValue = ref('')
const showError = ref(false)
const submitting = ref(false)
const startTime = ref(Date.now())

// 当前题目
const currentQuestion = computed(() => {
  if (!survey.value) return null
  return survey.value.questions[currentIndex.value] || null
})

// 进度百分比
const progressPercent = computed(() => {
  if (!survey.value || survey.value.questions.length === 0) return 0
  return Math.round(((currentIndex.value + 1) / survey.value.questions.length) * 100)
})

// 加载问卷
async function loadSurvey() {
  try {
    const res = await surveyApi.getSurvey(shareCode)
    survey.value = res.data
    needPassword.value = res.data.has_password
    startTime.value = Date.now()
  } catch (error: unknown) {
    const err = error as { message?: string }
    if (err.message?.includes('已结束')) {
      surveyEnded.value = true
    }
  } finally {
    loading.value = false
  }
}

loadSurvey()

// 密码验证
async function verifyPassword() {
  if (!password.value) {
    Taro.showToast({ title: '请输入密码', icon: 'none' })
    return
  }
  try {
    const res = await surveyApi.verifyPassword(shareCode, password.value)
    survey.value = res.data.survey
    passwordVerified.value = true
  } catch {
    Taro.showToast({ title: '密码错误', icon: 'none' })
  }
}

// 选择单选
function selectRadio(optionId: string) {
  if (!currentQuestion.value) return
  answers.value[currentQuestion.value.id] = optionId
  showError.value = false
}

// 切换多选
function toggleCheckbox(optionId: string) {
  if (!currentQuestion.value) return
  const qid = currentQuestion.value.id
  const current = (answers.value[qid] as string[]) || []
  if (current.includes(optionId)) {
    answers.value[qid] = current.filter(id => id !== optionId)
  } else {
    answers.value[qid] = [...current, optionId]
  }
  showError.value = false
}

// 评分
function selectRating(score: number) {
  if (!currentQuestion.value) return
  answers.value[currentQuestion.value.id] = score
  showError.value = false
}

// 下拉选择
function selectPicker(e: { detail: { value: number } }) {
  if (!currentQuestion.value) return
  const option = currentQuestion.value.options[e.detail.value]
  if (option) {
    answers.value[currentQuestion.value.id] = option.id
  }
}

function getPickerDisplay(): string {
  if (!currentQuestion.value) return ''
  const selectedId = answers.value[currentQuestion.value.id] as string
  const option = currentQuestion.value.options.find(o => o.id === selectedId)
  return option?.content || ''
}

// 上一题
function prevQuestion() {
  if (currentIndex.value > 0) {
    currentIndex.value--
    showError.value = false
  }
}

// 下一题
function nextQuestion() {
  if (!validateCurrent()) return
  // 保存文本答案
  saveTextAnswer()
  currentIndex.value++
  // 恢复新题目的文本值
  loadTextAnswer()
  showError.value = false
}

// 校验当前题
function validateCurrent(): boolean {
  if (!currentQuestion.value) return false
  const q = currentQuestion.value
  if (!q.required) return true

  const answer = answers.value[q.id]
  if (answer === undefined || answer === '' || (Array.isArray(answer) && answer.length === 0)) {
    showError.value = true
    Taro.showToast({ title: '请完成此题', icon: 'none' })
    return false
  }
  return true
}

// 保存文本答案
function saveTextAnswer() {
  if (currentQuestion.value?.question_type === 'text' && textValue.value) {
    answers.value[currentQuestion.value.id] = textValue.value
  }
}

// 加载文本答案
function loadTextAnswer() {
  if (currentQuestion.value?.question_type === 'text') {
    textValue.value = (answers.value[currentQuestion.value.id] as string) || ''
  } else {
    textValue.value = ''
  }
}

// 提交
async function handleSubmit() {
  if (!validateCurrent()) return
  saveTextAnswer()

  // 校验所有必填题
  if (!survey.value) return
  for (const q of survey.value.questions) {
    if (q.required) {
      const answer = answers.value[q.id]
      if (answer === undefined || answer === '' || (Array.isArray(answer) && answer.length === 0)) {
        Taro.showToast({ title: '请完成所有必填项', icon: 'none' })
        return
      }
    }
  }

  submitting.value = true
  const duration = Math.round((Date.now() - startTime.value) / 1000)

  try {
    const res = await surveyApi.submitSurvey(
      shareCode,
      Object.entries(answers.value).map(([question_id, value]) => ({
        question_id,
        value,
      })),
      duration,
      needPassword.value ? password.value : undefined,
    )

    // 保存到最近填写
    saveRecent()

    // 跳转结果页
    Taro.redirectTo({
      url: `/pages/result/index?message=${encodeURIComponent(res.data.thank_you_message || '感谢您的参与！')}`,
    })
  } catch {
    Taro.showToast({ title: '提交失败，请重试', icon: 'none' })
  } finally {
    submitting.value = false
  }
}

// 保存最近填写记录
function saveRecent() {
  if (!survey.value) return
  const stored = Taro.getStorageSync('recent_surveys') || '[]'
  let list: Array<{ shareCode: string; title: string; date: string }> = []
  try { list = JSON.parse(stored) } catch { list = [] }
  list.unshift({
    shareCode,
    title: survey.value.title,
    date: new Date().toLocaleDateString(),
  })
  list = list.slice(0, 10)
  Taro.setStorageSync('recent_surveys', JSON.stringify(list))
}
</script>

<style lang="scss">
.page {
  min-height: 100vh;
  background-color: #F1F5F9;
  padding-bottom: env(safe-area-inset-bottom);
}

.loading, .ended-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 80vh;
}

.loading-text {
  font-size: 28rpx;
  color: #64748B;
}

.ended-icon {
  font-size: 80rpx;
  margin-bottom: 24rpx;
}

.ended-text {
  font-size: 32rpx;
  font-weight: 600;
  color: #1E293B;
  margin-bottom: 12rpx;
}

.ended-hint {
  font-size: 26rpx;
  color: #94A3B8;
}

.password-page {
  padding: 80rpx 32rpx;
}

.password-title {
  text-align: center;
  font-size: 32rpx;
  font-weight: 600;
  color: #1E293B;
  margin-bottom: 48rpx;
}

.password-input {
  height: 80rpx;
  padding: 0 24rpx;
  background: #fff;
  border: 2rpx solid #CBD5E1;
  border-radius: 16rpx;
  font-size: 28rpx;
  margin-bottom: 24rpx;
}

.password-btn {
  height: 80rpx;
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
  border-radius: 16rpx;
  font-size: 28rpx;
  line-height: 80rpx;
  border: none;
}

.fill-page {
  padding: 32rpx;
}

.survey-header {
  background: #fff;
  border-radius: 16rpx;
  padding: 32rpx;
  margin-bottom: 24rpx;
}

.survey-title {
  font-size: 36rpx;
  font-weight: 700;
  color: #1E293B;
  margin-bottom: 12rpx;
}

.survey-desc {
  font-size: 26rpx;
  color: #64748B;
}

.progress-bar {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-bottom: 24rpx;
}

.progress-track {
  flex: 1;
  height: 12rpx;
  background: #E2E8F0;
  border-radius: 999rpx;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #2563EB, #3B82F6);
  border-radius: 999rpx;
  transition: width 0.3s ease;
}

.progress-text {
  font-size: 24rpx;
  color: #2563EB;
  font-weight: 500;
  min-width: 60rpx;
}

.question-card {
  background: #fff;
  border-radius: 16rpx;
  padding: 32rpx;
  margin-bottom: 24rpx;
}

.question-title {
  font-size: 30rpx;
  font-weight: 500;
  color: #1E293B;
  margin-bottom: 24rpx;
  line-height: 1.5;
}

.question-number {
  color: #2563EB;
  font-weight: 600;
  margin-right: 8rpx;
}

.required-mark {
  color: #DC2626;
  margin-left: 4rpx;
}

.options {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.option-item {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 20rpx;
  border: 2rpx solid #E2E8F0;
  border-radius: 12rpx;
  font-size: 28rpx;
  color: #334155;
  transition: all 0.15s;
}

.option-active {
  border-color: #2563EB;
  background: #EFF6FF;
}

.radio-circle {
  width: 32rpx;
  height: 32rpx;
  border-radius: 50%;
  border: 4rpx solid #CBD5E1;
  flex-shrink: 0;
}

.radio-active {
  border-color: #2563EB;
  background: #2563EB;
  box-shadow: inset 0 0 0 4rpx #fff;
}

.checkbox-box {
  width: 32rpx;
  height: 32rpx;
  border-radius: 6rpx;
  border: 4rpx solid #CBD5E1;
  flex-shrink: 0;
}

.checkbox-active {
  border-color: #2563EB;
  background: #2563EB;
}

.text-input {
  width: 100%;
  min-height: 200rpx;
  padding: 20rpx;
  border: 2rpx solid #E2E8F0;
  border-radius: 12rpx;
  font-size: 28rpx;
  background: #FAFAFA;
}

.rating-group {
  display: flex;
  gap: 24rpx;
  justify-content: center;
  padding: 24rpx 0;
}

.rating-star {
  font-size: 64rpx;
  color: #E2E8F0;
}

.star-active {
  color: #FBBF24;
}

.picker-display {
  padding: 20rpx;
  border: 2rpx solid #E2E8F0;
  border-radius: 12rpx;
  font-size: 28rpx;
  color: #334155;
}

.error-tip {
  font-size: 24rpx;
  color: #DC2626;
  margin-top: 16rpx;
}

.actions {
  display: flex;
  justify-content: space-between;
  padding: 24rpx 0;
}

.action-btn {
  height: 80rpx;
  padding: 0 48rpx;
  border-radius: 16rpx;
  font-size: 28rpx;
  line-height: 80rpx;
  border: none;
}

.btn-prev {
  background: #fff;
  color: #64748B;
  border: 2rpx solid #E2E8F0;
}

.btn-next {
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
}

.btn-submit {
  background: linear-gradient(135deg, #2563EB, #3B82F6);
  color: #fff;
}
</style>
