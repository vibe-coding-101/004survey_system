<template>
  <div class="animate-fade-in">
    <!-- 顶部欢迎栏 -->
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-6 gap-4">
      <div>
        <h1 class="text-2xl font-bold text-gray-900">欢迎回来，{{ userStore.nickname }}</h1>
        <p class="text-sm text-gray-500 mt-1">管理你的问卷，高效收集数据</p>
      </div>
      <button
        class="inline-flex items-center gap-2 h-10 px-5 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md active:scale-[0.97] transition-all whitespace-nowrap"
        @click="router.push({ name: 'SurveyCreate' })"
      >
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
        </svg>
        创建问卷
      </button>
    </div>

    <!-- 数据概览卡片 -->
    <div v-if="listLoading" class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
      <div v-for="i in 4" :key="i" class="bg-white rounded-lg p-5 border border-gray-200 animate-skeleton">
        <div class="h-4 bg-gray-200 rounded w-20 mb-3" />
        <div class="h-8 bg-gray-200 rounded w-16" />
      </div>
    </div>
    <div v-else class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
      <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition-all">
        <div class="text-sm text-gray-500 mb-1">总问卷数</div>
        <div class="text-[28px] font-bold text-gray-900 leading-tight">{{ surveyStore.totalSurveys }}</div>
      </div>
      <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition-all">
        <div class="text-sm text-gray-500 mb-1">收集中</div>
        <div class="text-[28px] font-bold text-primary-600 leading-tight">
          {{ surveyStore.surveyList.filter(s => s.status === 'collecting').length }}
        </div>
      </div>
      <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition-all">
        <div class="text-sm text-gray-500 mb-1">总回收量</div>
        <div class="text-[28px] font-bold text-gray-900 leading-tight">
          {{ surveyStore.surveyList.reduce((sum, s) => sum + s.response_count, 0) }}
        </div>
      </div>
      <div class="bg-white rounded-lg p-5 border border-gray-200 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition-all">
        <div class="text-sm text-gray-500 mb-1">草稿</div>
        <div class="text-[28px] font-bold text-warning-600 leading-tight">
          {{ surveyStore.surveyList.filter(s => s.status === 'draft').length }}
        </div>
      </div>
    </div>

    <!-- 问卷列表区域 -->
    <div class="bg-white rounded-lg border border-gray-200 shadow-sm">
      <!-- 列表头部:筛选 + 搜索 -->
      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between p-4 border-b border-gray-200 gap-3">
        <div class="flex gap-4">
          <button
            v-for="tab in statusTabs"
            :key="tab.value"
            :class="[
              'pb-2 text-sm font-medium border-b-2 transition-colors',
              activeStatus === tab.value
                ? 'border-primary-600 text-gray-900'
                : 'border-transparent text-gray-500 hover:text-gray-700',
            ]"
            @click="switchStatus(tab.value)"
          >
            {{ tab.label }}
          </button>
        </div>
        <div class="relative">
          <svg class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <input
            v-model="searchKeyword"
            type="text"
            placeholder="搜索问卷"
            class="h-9 pl-9 pr-3 w-full sm:w-56 border border-gray-200 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            @input="handleSearch"
          />
        </div>
      </div>

      <!-- 加载中 -->
      <div v-if="listLoading" class="p-4 space-y-3">
        <div v-for="i in 5" :key="i" class="h-14 bg-gray-100 rounded animate-skeleton" />
      </div>

      <!-- 空态 -->
      <div v-else-if="surveyStore.surveyList.length === 0" class="py-16 text-center">
        <div class="text-gray-400 text-5xl mb-4">📝</div>
        <h3 class="text-lg font-medium text-gray-700 mb-2">暂无问卷</h3>
        <p class="text-sm text-gray-500 mb-4">点击上方「创建问卷」开始你的第一份问卷</p>
        <button
          class="h-9 px-4 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md transition-all"
          @click="router.push({ name: 'SurveyCreate' })"
        >
          立即创建
        </button>
      </div>

      <!-- 问卷列表表格 -->
      <div v-else>
        <div class="hidden sm:grid grid-cols-12 gap-4 px-4 py-3 bg-gray-50 text-xs font-medium text-gray-500 border-b border-gray-200">
          <div class="col-span-5">问卷标题</div>
          <div class="col-span-2">状态</div>
          <div class="col-span-2">回收量</div>
          <div class="col-span-2">更新时间</div>
          <div class="col-span-1">操作</div>
        </div>

        <div
          v-for="survey in surveyStore.surveyList"
          :key="survey.id"
          class="grid grid-cols-1 sm:grid-cols-12 gap-2 sm:gap-4 px-4 py-4 border-b border-gray-100 hover:bg-gray-50/50 transition-colors items-center cursor-pointer"
          @click="router.push({ name: 'DataAnalysis', params: { id: survey.id } })"
        >
          <div class="sm:col-span-5">
            <div class="text-sm font-medium text-gray-900 truncate">{{ survey.title }}</div>
            <div class="text-xs text-gray-500 mt-0.5">{{ survey.question_count }} 道题</div>
          </div>
          <div class="sm:col-span-2">
            <span :class="statusBadgeClass(survey.status)">
              {{ statusLabel(survey.status) }}
            </span>
          </div>
          <div class="sm:col-span-2 text-sm text-gray-700">
            {{ survey.response_count }}
          </div>
          <div class="sm:col-span-2 text-xs text-gray-500">
            {{ formatDate(survey.updated_at) }}
          </div>
          <div class="sm:col-span-1" @click.stop>
            <div class="relative">
              <button
                class="p-1.5 text-gray-400 hover:text-gray-700 rounded transition-colors"
                @click="toggleMenu(survey.id)"
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z" />
                </svg>
              </button>
              <div
                v-if="openMenuId === survey.id"
                class="absolute right-0 top-8 bg-white border border-gray-200 rounded-lg shadow-lg py-1 z-20 min-w-[120px] animate-scale-in"
              >
                <button
                  v-if="survey.status === 'draft'"
                  class="w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
                  @click="router.push({ name: 'SurveyEdit', params: { id: survey.id } })"
                >
                  编辑
                </button>
                <button
                  v-if="survey.status === 'draft'"
                  class="w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
                  @click="handlePublish(survey.id)"
                >
                  发布
                </button>
                <button
                  v-if="survey.status === 'collecting'"
                  class="w-full text-left px-3 py-2 text-sm text-primary-600 hover:bg-gray-50"
                  @click="handleViewLink(survey)"
                >
                  查看链接
                </button>
                <button
                  class="w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
                  @click="handleDuplicate(survey.id)"
                >
                  复制
                </button>
                <button
                  v-if="survey.status === 'collecting'"
                  class="w-full text-left px-3 py-2 text-sm text-warning-600 hover:bg-gray-50"
                  @click="handleClose(survey.id)"
                >
                  停止收集
                </button>
                <button
                  class="w-full text-left px-3 py-2 text-sm text-error-600 hover:bg-gray-50"
                  @click="handleDelete(survey)"
                >
                  删除
                </button>
              </div>
            </div>
          </div>
        </div>

        <div v-if="surveyStore.totalSurveys > surveyStore.pageSize" class="flex items-center justify-between px-4 py-3">
          <span class="text-sm text-gray-500">
            共 {{ surveyStore.totalSurveys }} 份问卷
          </span>
          <div class="flex items-center gap-2">
            <button
              :disabled="surveyStore.currentPage <= 1"
              class="px-3 py-1.5 text-sm border border-gray-200 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              @click="loadPage(surveyStore.currentPage - 1)"
            >
              上一页
            </button>
            <button
              :disabled="surveyStore.currentPage * surveyStore.pageSize >= surveyStore.totalSurveys"
              class="px-3 py-1.5 text-sm border border-gray-200 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              @click="loadPage(surveyStore.currentPage + 1)"
            >
              下一页
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- 发布成功弹窗 -->
  <div v-if="publishResult" class="fixed inset-0 z-50 flex items-center justify-center">
    <div class="absolute inset-0 bg-black/50" @click="publishResult = null" />
    <div class="relative bg-white rounded-xl p-6 max-w-md w-full mx-4 shadow-xl animate-scale-in">
      <div class="flex items-center gap-2 mb-4">
        <div class="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center">
          <svg class="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 6m2 6" />
          </svg>
        </div>
        <h3 class="text-lg font-semibold text-gray-900">发布成功</h3>
      </div>
      <p class="text-sm text-gray-500 mb-3">用户可通过以下链接填写问卷：</p>
      <div class="flex gap-2">
        <input
          :value="shareLink"
          readonly
          class="flex-1 h-9 px-3 border border-gray-200 rounded-md text-sm bg-gray-50"
        />
        <button
          class="h-9 px-4 text-sm bg-gradient-primary text-white rounded-md hover:shadow-md transition-all whitespace-nowrap"
          @click="copyShareLink"
        >
          复制链接
        </button>
      </div>
      <div class="flex justify-end mt-4">
        <button
          class="px-4 py-2 text-sm text-gray-500 hover:text-gray-700"
          @click="publishResult = null"
        >
          关闭
        </button>
      </div>
    </div>
  </div>

  <!-- 删除确认弹窗 -->
  <div v-if="deleteTarget" class="fixed inset-0 z-50 flex items-center justify-center">
    <div class="absolute inset-0 bg-black/50" @click="deleteTarget = null" />
    <div class="relative bg-white rounded-xl p-6 max-w-md w-full mx-4 shadow-xl animate-scale-in">
      <h3 class="text-lg font-semibold text-gray-900 mb-2">确认删除</h3>
      <p class="text-sm text-gray-600 mb-4">
        确定要删除「{{ deleteTarget.title }}」吗？此操作不可撤销。
      </p>
      <div class="flex justify-end gap-3">
        <button
          class="px-4 py-2 text-sm border border-gray-200 rounded-md hover:bg-gray-50"
          @click="deleteTarget = null"
        >
          取消
        </button>
        <button
          class="px-4 py-2 text-sm bg-error-600 text-white rounded-md hover:bg-red-700"
          @click="confirmDelete"
        >
          删除
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useSurveyStore } from '@/stores/survey'
import { showToast } from '@/api/request'
import type { SurveyListItem } from '@/api/survey'

const router = useRouter()
const userStore = useUserStore()
const surveyStore = useSurveyStore()

const listLoading = ref(true)
const activeStatus = ref<'all' | 'draft' | 'collecting' | 'closed'>('all')
const searchKeyword = ref('')
const openMenuId = ref<string | null>(null)
const deleteTarget = ref<SurveyListItem | null>(null)
const publishResult = ref<{ share_url: string; share_code: string } | null>(null)

const shareLink = computed(() => {
  if (!publishResult.value) return ''
  return publishResult.value.share_url || `${window.location.origin}/fill/${publishResult.value.share_code}`
})

const statusTabs = [
  { label: '全部', value: 'all' as const },
  { label: '草稿', value: 'draft' as const },
  { label: '收集中', value: 'collecting' as const },
  { label: '已结束', value: 'closed' as const },
]

onMounted(async () => {
  await surveyStore.fetchList()
  listLoading.value = false
})

function handleClickOutside() {
  openMenuId.value = null
}
onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))

function switchStatus(status: typeof activeStatus.value) {
  activeStatus.value = status
  surveyStore.fetchList({
    status: status === 'all' ? undefined : status,
    keyword: searchKeyword.value || undefined,
  })
}

let searchTimer: ReturnType<typeof setTimeout>
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    surveyStore.fetchList({
      status: activeStatus.value === 'all' ? undefined : activeStatus.value,
      keyword: searchKeyword.value || undefined,
    })
  }, 300)
}

function loadPage(page: number) {
  surveyStore.fetchList({
    page,
    status: activeStatus.value === 'all' ? undefined : activeStatus.value,
    keyword: searchKeyword.value || undefined,
  })
}

function toggleMenu(id: string) {
  openMenuId.value = openMenuId.value === id ? null : id
}

async function handlePublish(id: string) {
  openMenuId.value = null
  try {
    const res = await surveyStore.publishSurvey(id)
    publishResult.value = res
  } catch {
    // 错误由拦截器处理
  }
}

function handleViewLink(survey: SurveyListItem) {
  openMenuId.value = null
  const code = survey.share_code ?? ''
  const link = `${window.location.origin}/fill/${code}`
  publishResult.value = { share_url: link, share_code: code }
}

function copyShareLink() {
  navigator.clipboard.writeText(shareLink.value)
  showToast('链接已复制', 'success')
}

async function handleClose(id: string) {
  openMenuId.value = null
  await surveyStore.closeSurvey(id)
}

async function handleDuplicate(id: string) {
  openMenuId.value = null
  await surveyStore.duplicateSurvey(id)
}

function handleDelete(survey: SurveyListItem) {
  openMenuId.value = null
  deleteTarget.value = survey
}

async function confirmDelete() {
  if (deleteTarget.value) {
    try {
      await surveyStore.deleteSurvey(deleteTarget.value.id)
    } catch {
      // 错误由拦截器处理
    }
    deleteTarget.value = null
  }
}

function statusBadgeClass(status: string) {
  const map: Record<string, string> = {
    draft: 'bg-gray-100 text-gray-500',
    collecting: 'bg-primary-100 text-primary-600',
    closed: 'bg-error-100 text-error-600',
  }
  return `inline-block px-2 py-0.5 rounded text-xs font-medium ${map[status] || ''}`
}

function statusLabel(status: string) {
  const map: Record<string, string> = { draft: '草稿', collecting: '收集中', closed: '已结束' }
  return map[status] || status
}

function formatDate(dateStr: string) {
  const d = new Date(dateStr)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}
</script>
