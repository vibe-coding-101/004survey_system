<template>
  <div class="animate-fade-in h-[calc(100vh-4rem)] flex flex-col -m-6">
    <!-- 顶部工具栏 -->
    <div class="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-4 flex-shrink-0">
      <div class="flex items-center gap-3">
        <button class="text-sm text-gray-500 hover:text-gray-700" @click="router.push('/')">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <div class="w-px h-6 bg-gray-200" />
        <input
          v-model="surveyTitle"
          type="text"
          placeholder="请输入问卷标题"
          class="text-base font-medium text-gray-900 placeholder-gray-300 border-0 outline-none bg-transparent w-60"
        />
      </div>
      <div class="flex items-center gap-2">
        <span v-if="saveStatus === 'saving'" class="text-xs text-gray-400">保存中...</span>
        <span v-else-if="saveStatus === 'saved'" class="text-xs text-success-600">已保存</span>
        <span v-else-if="saveStatus === 'error'" class="text-xs text-error-600">保存失败</span>

        <button
          class="h-8 px-3 text-sm border border-gray-200 rounded-md text-gray-600 hover:bg-gray-50 transition-colors"
          @click="handlePreview"
        >
          预览
        </button>
        <button
          class="h-8 px-3 text-sm border border-gray-200 rounded-md text-gray-600 hover:bg-gray-50 transition-colors"
          @click="handleSave"
          :disabled="saveStatus === 'saving'"
        >
          保存
        </button>
        <button
          class="h-8 px-4 text-sm bg-gradient-primary text-white rounded-md hover:shadow-md active:scale-[0.97] transition-all"
          @click="handlePublish"
        >
          发布
        </button>
      </div>
    </div>

    <!-- 三栏布局 -->
    <div class="flex-1 flex overflow-hidden">
      <!-- 左侧：题型选择面板 -->
      <div class="w-60 border-r border-gray-200 bg-white p-4 flex-shrink-0 overflow-y-auto hidden lg:block">
        <h4 class="text-sm font-semibold text-gray-700 mb-3">题型</h4>
        <div class="space-y-2">
          <button
            v-for="type in questionTypes"
            :key="type.value"
            class="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg border border-gray-200 text-sm text-gray-700 hover:border-primary-300 hover:bg-primary-50 transition-all cursor-pointer"
            @click="addQuestion(type.value)"
          >
            <span class="text-lg">{{ type.icon }}</span>
            <span>{{ type.label }}</span>
          </button>
        </div>
      </div>

      <!-- 中间：编辑区域 -->
      <div class="flex-1 overflow-y-auto bg-gray-50 p-6">
        <!-- 问卷描述编辑 -->
        <div class="bg-white rounded-lg border border-gray-200 p-5 mb-4">
          <textarea
            v-model="surveyDescription"
            placeholder="请输入问卷描述（可选）"
            rows="2"
            class="w-full text-sm text-gray-600 placeholder-gray-300 border-0 outline-none resize-none"
          />
        </div>

        <!-- 题目列表 -->
        <div class="space-y-3">
          <QuestionEditor
            v-for="(question, index) in questions"
            :key="question.sort_order"
            :question="question"
            :index="index"
            :selected="selectedQuestionIndex === index"
            @select="selectedQuestionIndex = index"
            @update="updateQuestion(index, $event)"
            @delete="deleteQuestion(index)"
          />
        </div>

        <!-- 空态引导 -->
        <div
          v-if="questions.length === 0"
          class="bg-white rounded-lg border-2 border-dashed border-gray-300 p-12 text-center"
        >
          <div class="text-gray-400 text-4xl mb-3">📋</div>
          <h3 class="text-base font-medium text-gray-600 mb-2">添加你的第一道题目</h3>
          <p class="text-sm text-gray-400 mb-4">点击左侧题型或使用下方按钮添加</p>
          <!-- 移动端题型选择 -->
          <div class="flex flex-wrap justify-center gap-2 lg:hidden">
            <button
              v-for="type in questionTypes"
              :key="type.value"
              class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-gray-200 text-xs text-gray-600 hover:border-primary-300 hover:bg-primary-50 transition-all"
              @click="addQuestion(type.value)"
            >
              <span>{{ type.icon }}</span>
              {{ type.label }}
            </button>
          </div>
        </div>

        <!-- 添加题目按钮 -->
        <div v-if="questions.length > 0" class="mt-3 flex justify-center">
          <button
            class="inline-flex items-center gap-2 px-4 py-2 border-2 border-dashed border-gray-300 rounded-lg text-sm text-gray-500 hover:border-primary-300 hover:text-primary-600 transition-all"
            @click="addQuestion('radio')"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
            </svg>
            添加题目
          </button>
        </div>
      </div>

      <!-- 右侧：属性配置面板 -->
      <div
        v-if="selectedQuestionIndex !== null && questions[selectedQuestionIndex]"
        class="w-[300px] border-l border-gray-200 bg-white p-4 flex-shrink-0 overflow-y-auto hidden xl:block"
      >
        <h4 class="text-sm font-semibold text-gray-700 mb-4">题目属性</h4>

        <div class="space-y-4">
          <!-- 必填开关 -->
          <div class="flex items-center justify-between">
            <span class="text-sm text-gray-600">必填</span>
            <button
              :class="[
                'relative w-10 h-5 rounded-full transition-colors',
                questions[selectedQuestionIndex].required ? 'bg-primary-600' : 'bg-gray-300',
              ]"
              @click="toggleRequired"
            >
              <span
                :class="[
                  'absolute top-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform',
                  questions[selectedQuestionIndex].required ? 'left-[22px]' : 'left-0.5',
                ]"
              />
            </button>
          </div>

          <!-- 题型信息 -->
          <div>
            <span class="text-sm text-gray-500">题型：</span>
            <span class="text-sm text-gray-700">
              {{ questionTypeLabel(questions[selectedQuestionIndex].question_type) }}
            </span>
          </div>

          <!-- 题号显示 -->
          <div class="flex items-center justify-between">
            <span class="text-sm text-gray-600">显示题号</span>
            <button class="relative w-10 h-5 rounded-full bg-primary-600 transition-colors">
              <span class="absolute top-0.5 left-[22px] w-4 h-4 bg-white rounded-full shadow" />
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 预览弹窗 -->
    <div v-if="showPreview" class="fixed inset-0 z-50 flex items-center justify-center">
      <div class="absolute inset-0 bg-black/50" @click="showPreview = false" />
      <div class="relative bg-white rounded-xl w-full max-w-2xl max-h-[80vh] overflow-y-auto mx-4 shadow-xl animate-scale-in">
        <div class="sticky top-0 bg-white border-b border-gray-200 p-4 flex items-center justify-between">
          <h3 class="text-lg font-semibold text-gray-900">问卷预览</h3>
          <button class="text-gray-400 hover:text-gray-600" @click="showPreview = false">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <div class="p-6">
          <div class="max-w-lg mx-auto">
            <h2 class="text-xl font-bold text-gray-900 mb-2">{{ surveyTitle || '未命名问卷' }}</h2>
            <p v-if="surveyDescription" class="text-sm text-gray-500 mb-6">{{ surveyDescription }}</p>
            <div class="space-y-6">
              <QuestionRenderer
                v-for="q in questions"
                :key="q.sort_order"
                :question="q"
                :model-value="null"
              />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 发布弹窗 -->
    <div v-if="showPublishModal" class="fixed inset-0 z-50 flex items-center justify-center">
      <div class="absolute inset-0 bg-black/50" @click="showPublishModal = false" />
      <div class="relative bg-white rounded-xl w-full max-w-md mx-4 shadow-xl animate-scale-in p-6">
        <h3 class="text-lg font-semibold text-gray-900 mb-4">发布成功</h3>

        <div v-if="publishData" class="space-y-4">
          <!-- 分享链接 -->
          <div>
            <label class="text-sm text-gray-500 mb-1 block">分享链接</label>
            <div class="flex items-center gap-2">
              <input
                :value="publishData.share_url"
                readonly
                class="flex-1 h-9 px-3 border border-gray-200 rounded-md text-sm bg-gray-50"
              />
              <button
                class="h-9 px-3 bg-primary-600 text-white rounded-md text-sm hover:bg-primary-500 transition-colors"
                @click="copyToClipboard(publishData!.share_url)"
              >
                复制
              </button>
            </div>
          </div>

          <!-- 二维码（占位） -->
          <div class="text-center py-4">
            <div class="w-32 h-32 bg-gray-100 rounded-lg mx-auto flex items-center justify-center text-gray-400">
              二维码
            </div>
            <p class="text-xs text-gray-500 mt-2">扫描二维码直接填写</p>
          </div>
        </div>

        <div class="flex justify-end mt-4">
          <button
            class="px-4 py-2 text-sm bg-gradient-primary text-white rounded-md"
            @click="showPublishModal = false"
          >
            完成
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useSurveyStore } from '@/stores/survey'
import type { Question } from '@/api/survey'
import { showToast } from '@/api/request'
import QuestionEditor from '@/components/QuestionEditor.vue'
import QuestionRenderer from '@/components/QuestionRenderer.vue'

const router = useRouter()
const route = useRoute()
const surveyStore = useSurveyStore()

const surveyTitle = ref('')
const surveyDescription = ref('')
const questions = ref<Question[]>([])
const selectedQuestionIndex = ref<number | null>(null)
const saveStatus = ref<'idle' | 'saving' | 'saved' | 'error'>('idle')
const showPreview = ref(false)
const showPublishModal = ref(false)
const publishData = ref<{ share_url: string; share_code: string } | null>(null)

// 自动保存定时器
let autoSaveTimer: ReturnType<typeof setInterval> | null = null

// 题型列表
const questionTypes = [
  { value: 'radio' as const, label: '单选题', icon: '◉' },
  { value: 'checkbox' as const, label: '多选题', icon: '☑' },
  { value: 'text' as const, label: '填空题', icon: '✎' },
  { value: 'rating' as const, label: '评分题', icon: '★' },
  { value: 'select' as const, label: '下拉选择', icon: '▾' },
]

// 初始化：编辑已有问卷 or 新建
onMounted(async () => {
  const surveyId = route.params.id as string
  if (surveyId) {
    const survey = await surveyStore.fetchDetail(surveyId)
    if (survey) {
      surveyTitle.value = survey.title
      surveyDescription.value = survey.description || ''
      questions.value = [...survey.questions]
    }
  } else {
    // 新建模式：创建空白问卷
    try {
      const survey = await surveyStore.createSurvey('未命名问卷')
      router.replace({ name: 'SurveyEdit', params: { id: survey.id } })
    } catch {
      // 错误由拦截器处理
    }
  }

  // 启动自动保存（30 秒）
  autoSaveTimer = setInterval(() => {
    if (surveyTitle.value && questions.value.length > 0) {
      handleSave()
    }
  }, 30000)
})

onUnmounted(() => {
  if (autoSaveTimer) clearInterval(autoSaveTimer)
  surveyStore.resetCurrent()
})

// 添加题目
function addQuestion(type: Question['question_type']) {
  const newQuestion: Question = {
    sort_order: questions.value.length + 1,
    question_type: type,
    title: '',
    options: type === 'text' || type === 'rating'
      ? []
      : [
          { id: `opt_${Date.now()}_1`, content: '选项 1' },
          { id: `opt_${Date.now()}_2`, content: '选项 2' },
        ],
    required: false,
    settings: {},
  }
  questions.value.push(newQuestion)
  selectedQuestionIndex.value = questions.value.length - 1
}

// 更新题目
function updateQuestion(index: number, question: Question) {
  questions.value[index] = question
}

// 删除题目
function deleteQuestion(index: number) {
  questions.value.splice(index, 1)
  // 重新排序
  questions.value.forEach((q: Question, i: number) => {
    q.sort_order = i + 1
  })
  if (selectedQuestionIndex.value !== null && selectedQuestionIndex.value >= questions.value.length) {
    selectedQuestionIndex.value = questions.value.length - 1
  }
}

// 切换必填
function toggleRequired() {
  if (selectedQuestionIndex.value !== null) {
    questions.value[selectedQuestionIndex.value].required = !questions.value[selectedQuestionIndex.value].required
  }
}

// 保存
async function handleSave() {
  const surveyId = route.params.id as string
  if (!surveyId) return

  if (!surveyTitle.value.trim()) {
    showToast('请填写问卷标题', 'warning')
    return
  }

  saveStatus.value = 'saving'
  try {
    await surveyStore.updateSurvey(surveyId, {
      title: surveyTitle.value,
      description: surveyDescription.value,
      questions: questions.value,
    })
    saveStatus.value = 'saved'
    setTimeout(() => {
      if (saveStatus.value === 'saved') saveStatus.value = 'idle'
    }, 2000)
  } catch {
    saveStatus.value = 'error'
  }
}

// 预览
function handlePreview() {
  showPreview.value = true
}

// 发布
async function handlePublish() {
  if (!surveyTitle.value.trim()) {
    showToast('请填写问卷标题', 'warning')
    return
  }
  if (questions.value.length === 0) {
    showToast('请至少添加一道题目', 'warning')
    return
  }

  // 先保存
  await handleSave()

  const surveyId = route.params.id as string
  try {
    const result = await surveyStore.publishSurvey(surveyId)
    publishData.value = result
    showPublishModal.value = true
  } catch {
    // 错误由拦截器处理
  }
}

// 复制到剪贴板
async function copyToClipboard(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    showToast('已复制到剪贴板', 'success')
  } catch {
    showToast('复制失败', 'error')
  }
}

// 题型标签
function questionTypeLabel(type: string) {
  const map: Record<string, string> = {
    radio: '单选题',
    checkbox: '多选题',
    text: '填空题',
    rating: '评分题',
    select: '下拉选择',
  }
  return map[type] || type
}
</script>
