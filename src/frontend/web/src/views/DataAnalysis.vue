<template>
  <div class="animate-fade-in">
    <!-- 面包屑 + 标题 -->
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-6 gap-3">
      <div>
        <div class="flex items-center gap-2 text-sm text-gray-500 mb-1">
          <router-link to="/" class="hover:text-primary-600">工作台</router-link>
          <span>/</span>
          <span>数据分析</span>
        </div>
        <h1 class="text-2xl font-bold text-gray-900">{{ surveyTitle }}</h1>
      </div>
      <div class="flex items-center gap-2">
        <button
          class="h-9 px-3 text-sm border border-gray-200 rounded-md text-gray-600 hover:bg-gray-50 transition-colors flex items-center gap-1.5"
          @click="handleExport('csv')"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          CSV
        </button>
        <button
          class="h-9 px-3 text-sm border border-gray-200 rounded-md text-gray-600 hover:bg-gray-50 transition-colors flex items-center gap-1.5"
          @click="handleExport('xlsx')"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          Excel
        </button>
      </div>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="space-y-4">
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div v-for="i in 4" :key="i" class="bg-white rounded-lg p-5 border border-gray-200 animate-skeleton">
          <div class="h-4 bg-gray-200 rounded w-20 mb-3" />
          <div class="h-8 bg-gray-200 rounded w-16" />
        </div>
      </div>
    </div>

    <template v-else>
      <!-- 概览卡片组 -->
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
        <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm">
          <div class="text-sm text-gray-500 mb-1">回收量</div>
          <div class="text-[28px] font-bold text-gray-900 leading-tight">{{ overview?.total_responses || 0 }}</div>
        </div>
        <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm">
          <div class="text-sm text-gray-500 mb-1">完成率</div>
          <div class="text-[28px] font-bold text-primary-600 leading-tight">
            {{ overview ? Math.round(overview.completion_rate * 100) : 0 }}%
          </div>
        </div>
        <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm">
          <div class="text-sm text-gray-500 mb-1">平均用时</div>
          <div class="text-[28px] font-bold text-gray-900 leading-tight">
            {{ overview ? formatDuration(overview.avg_duration_seconds) : '-' }}
          </div>
        </div>
        <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm">
          <div class="text-sm text-gray-500 mb-1">本周新增</div>
          <div class="text-[28px] font-bold text-success-600 leading-tight">{{ overview?.week_responses || 0 }}</div>
        </div>
      </div>

      <!-- 题目统计区域 -->
      <div class="mb-6">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">题目统计</h2>

        <!-- 暂无数据 -->
        <div v-if="!questionStats || questionStats.length === 0" class="bg-white rounded-lg border border-gray-200 p-12 text-center">
          <div class="text-gray-400 text-4xl mb-3">📊</div>
          <h3 class="text-base font-medium text-gray-600 mb-1">暂无回收数据</h3>
          <p class="text-sm text-gray-400">分享问卷链接开始收集数据</p>
        </div>

        <!-- 各题目统计卡片 -->
        <div v-else class="space-y-4">
          <div
            v-for="stat in questionStats"
            :key="stat.question_id"
            class="bg-white rounded-lg border border-gray-200 p-5"
          >
            <div class="flex items-center justify-between mb-4">
              <div>
                <h3 class="text-base font-medium text-gray-900">{{ stat.title }}</h3>
                <span class="text-xs text-gray-500">{{ stat.response_count }} 人回答</span>
              </div>
              <span class="px-2 py-0.5 rounded bg-gray-100 text-xs text-gray-500">
                {{ questionTypeLabel(stat.question_type) }}
              </span>
            </div>

            <!-- 单选/多选/下拉 统计：选项列表 -->
            <div v-if="stat.question_type === 'radio' || stat.question_type === 'checkbox' || stat.question_type === 'select'">
              <div
                v-for="option in (stat.stats as OptionStats).option_counts"
                :key="option.option_id"
                class="mb-3"
              >
                <div class="flex items-center justify-between mb-1">
                  <span class="text-sm text-gray-700">{{ option.content }}</span>
                  <span class="text-sm font-medium text-gray-900">
                    {{ option.count }} ({{ Math.round(option.percentage * 100) }}%)
                  </span>
                </div>
                <div class="h-2 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    class="h-full bg-gradient-progress rounded-full transition-all duration-500"
                    :style="{ width: `${option.percentage * 100}%` }"
                  />
                </div>
              </div>
            </div>

            <!-- 评分题统计：分数分布 -->
            <div v-else-if="stat.question_type === 'rating'">
              <div class="flex items-center gap-2 mb-3">
                <span class="text-sm text-gray-500">平均分：</span>
                <span class="text-2xl font-bold text-primary-600">
                  {{ (stat.stats as RatingStats).avg_score.toFixed(1) }}
                </span>
              </div>
              <div class="flex items-end gap-2 h-20">
                <div
                  v-for="score in (stat.stats as RatingStats).score_distribution"
                  :key="score.score"
                  class="flex-1 flex flex-col items-center"
                >
                  <div
                    class="w-full bg-gradient-primary rounded-t transition-all duration-500"
                    :style="{ height: `${(score.count / Math.max(...(stat.stats as RatingStats).score_distribution.map(s => s.count))) * 60}px` }"
                  />
                  <span class="text-xs text-gray-500 mt-1">{{ score.score }}星</span>
                </div>
              </div>
            </div>

            <!-- 填空题统计：文本列表 -->
            <div v-else-if="stat.question_type === 'text'">
              <div class="space-y-2">
                <div
                  v-for="(answer, ai) in (stat.stats as TextStats).recent_answers"
                  :key="ai"
                  class="px-3 py-2 bg-gray-50 rounded-md text-sm text-gray-700"
                >
                  {{ answer }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 答卷明细 -->
      <div>
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-lg font-semibold text-gray-900">答卷明细</h2>
          <div class="flex items-center gap-2">
            <input
              v-model="dateFilter.start"
              type="date"
              class="h-8 px-2 border border-gray-200 rounded-md text-xs"
              @change="loadResponses"
            />
            <span class="text-xs text-gray-400">至</span>
            <input
              v-model="dateFilter.end"
              type="date"
              class="h-8 px-2 border border-gray-200 rounded-md text-xs"
              @change="loadResponses"
            />
          </div>
        </div>

        <div class="bg-white rounded-lg border border-gray-200">
          <!-- 表头 -->
          <div class="hidden sm:grid grid-cols-12 gap-4 px-4 py-3 bg-gray-50 text-xs font-medium text-gray-500 border-b border-gray-200">
            <div class="col-span-2">提交时间</div>
            <div class="col-span-2">用时</div>
            <div class="col-span-3">IP 地址</div>
            <div class="col-span-3">回答预览</div>
            <div class="col-span-2">操作</div>
          </div>

          <!-- 加载中 -->
          <div v-if="responsesLoading" class="p-4 space-y-3">
            <div v-for="i in 3" :key="i" class="h-12 bg-gray-100 rounded animate-skeleton" />
          </div>

          <!-- 空态 -->
          <div v-else-if="responses.length === 0" class="py-8 text-center">
            <p class="text-sm text-gray-400">暂无答卷数据</p>
          </div>

          <!-- 答卷列表 -->
          <template v-else>
            <div
              v-for="resp in responses"
              :key="resp.id"
              class="grid grid-cols-1 sm:grid-cols-12 gap-2 sm:gap-4 px-4 py-3 border-b border-gray-100 hover:bg-gray-50/50 transition-colors items-center"
            >
              <div class="sm:col-span-2 text-sm text-gray-700">
                {{ formatDateTime(resp.submitted_at) }}
              </div>
              <div class="sm:col-span-2 text-sm text-gray-700">
                {{ formatDuration(resp.duration_seconds) }}
              </div>
              <div class="sm:col-span-3 text-sm text-gray-500">
                {{ resp.ip_address }}
              </div>
              <div class="sm:col-span-3 text-xs text-gray-500 truncate">
                {{ formatPreview(resp.answers_preview) }}
              </div>
              <div class="sm:col-span-2">
                <button
                  class="text-sm text-primary-600 hover:underline"
                  @click="viewResponseDetail(resp.id)"
                >
                  查看详情
                </button>
              </div>
            </div>
          </template>
        </div>
      </div>
    </template>

    <!-- 答卷详情弹窗 -->
    <div v-if="showDetailModal" class="fixed inset-0 z-50 flex items-center justify-center">
      <div class="absolute inset-0 bg-black/50" @click="showDetailModal = false" />
      <div class="relative bg-white rounded-xl w-full max-w-lg max-h-[80vh] overflow-y-auto mx-4 shadow-xl animate-scale-in">
        <div class="sticky top-0 bg-white border-b border-gray-200 p-4 flex items-center justify-between">
          <h3 class="text-lg font-semibold text-gray-900">答卷详情</h3>
          <button class="text-gray-400 hover:text-gray-600" @click="showDetailModal = false">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <div v-if="responseDetail" class="p-4 space-y-4">
          <div class="text-sm text-gray-500">
            提交时间：{{ formatDateTime(responseDetail.submitted_at) }} |
            用时：{{ formatDuration(responseDetail.duration_seconds) }}
          </div>
          <div
            v-for="answer in responseDetail.answers"
            :key="answer.question_id"
            class="border-b border-gray-100 pb-3"
          >
            <div class="text-sm font-medium text-gray-900 mb-1">{{ answer.question_title }}</div>
            <div class="text-sm text-gray-700">{{ answer.value_display || answer.value }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { statisticsApi, type StatsOverview, type QuestionStats, type OptionStats, type RatingStats, type TextStats, type ResponseItem, type ResponseDetail } from '@/api/statistics'
import { useSurveyStore } from '@/stores/survey'
import { showToast } from '@/api/request'

const route = useRoute()
const surveyId = route.params.id as string
const surveyStore = useSurveyStore()

const surveyTitle = ref('')
const loading = ref(true)
const responsesLoading = ref(false)

// 概览数据
const overview = ref<StatsOverview | null>(null)
const questionStats = ref<QuestionStats[]>([])
const responses = ref<ResponseItem[]>([])
const responseDetail = ref<ResponseDetail | null>(null)
const showDetailModal = ref(false)

// 日期筛选
const dateFilter = ref({
  start: '',
  end: '',
})

// 加载数据
onMounted(async () => {
  try {
    // 加载问卷信息
    const survey = await surveyStore.fetchDetail(surveyId)
    if (survey) surveyTitle.value = survey.title

    // 并行加载统计数据
    const [overviewRes, statsRes] = await Promise.all([
      statisticsApi.getOverview(surveyId),
      statisticsApi.getQuestionStats(surveyId),
    ])

    overview.value = overviewRes.data
    questionStats.value = statsRes.data.questions

    // 加载答卷列表
    await loadResponses()
  } catch {
    // 错误由拦截器处理
  } finally {
    loading.value = false
  }
})

// 加载答卷列表
async function loadResponses() {
  responsesLoading.value = true
  try {
    const res = await statisticsApi.getResponses(surveyId, {
      start_date: dateFilter.value.start || undefined,
      end_date: dateFilter.value.end || undefined,
    })
    responses.value = res.data.items
  } catch {
    // 错误由拦截器处理
  } finally {
    responsesLoading.value = false
  }
}

// 查看答卷详情
async function viewResponseDetail(responseId: string) {
  try {
    const res = await statisticsApi.getResponseDetail(surveyId, responseId)
    responseDetail.value = res.data
    showDetailModal.value = true
  } catch {
    showToast('加载失败', 'error')
  }
}

// 导出
async function handleExport(format: 'xlsx' | 'csv') {
  try {
    const res = await statisticsApi.exportData(surveyId, format, {
      start_date: dateFilter.value.start || undefined,
      end_date: dateFilter.value.end || undefined,
    })
    // 创建下载链接
    const blob = new Blob([res as unknown as BlobPart], {
      type: format === 'xlsx'
        ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        : 'text/csv',
    })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `survey_${surveyId}_responses.${format}`
    link.click()
    URL.revokeObjectURL(url)
    showToast('导出成功', 'success')
  } catch {
    showToast('导出失败，请重试', 'error')
  }
}

// 格式化函数
function formatDuration(seconds: number): string {
  if (seconds < 60) return `${seconds}秒`
  const min = Math.floor(seconds / 60)
  const sec = seconds % 60
  return sec > 0 ? `${min}分${sec}秒` : `${min}分`
}

function formatDateTime(dateStr: string): string {
  const d = new Date(dateStr)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function formatPreview(preview: Record<string, string | number>): string {
  return Object.values(preview).slice(0, 2).join(' / ')
}

function questionTypeLabel(type: string): string {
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
