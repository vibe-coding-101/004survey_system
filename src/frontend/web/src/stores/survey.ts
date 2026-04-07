import { defineStore } from 'pinia'
import { ref } from 'vue'
import { surveyApi, type Survey, type SurveyListItem, type Question } from '@/api/survey'
import { showToast } from '@/api/request'

export const useSurveyStore = defineStore('survey', () => {
  // 问卷列表
  const surveyList = ref<SurveyListItem[]>([])
  const totalSurveys = ref(0)
  const currentPage = ref(1)
  const pageSize = ref(20)
  const listLoading = ref(false)

  // 当前编辑的问卷
  const currentSurvey = ref<Survey | null>(null)
  const currentQuestions = ref<Question[]>([])
  const detailLoading = ref(false)

  // 获取问卷列表
  async function fetchList(params?: {
    page?: number
    page_size?: number
    status?: 'draft' | 'collecting' | 'closed'
    keyword?: string
  }) {
    listLoading.value = true
    try {
      const res = await surveyApi.getList(params)
      surveyList.value = res.data.items
      totalSurveys.value = res.data.total
      currentPage.value = res.data.page
      pageSize.value = res.data.page_size
    } catch {
      // 错误由 Axios 拦截器处理
    } finally {
      listLoading.value = false
    }
  }

  // 获取问卷详情
  async function fetchDetail(id: string) {
    detailLoading.value = true
    try {
      const res = await surveyApi.getDetail(id)
      currentSurvey.value = res.data
      currentQuestions.value = res.data.questions || []
      return res.data
    } catch {
      return null
    } finally {
      detailLoading.value = false
    }
  }

  // 创建问卷
  async function createSurvey(title: string, description = '') {
    const res = await surveyApi.create({ title, description })
    showToast('问卷创建成功', 'success')
    return res.data
  }

  // 更新问卷（含题目）
  async function updateSurvey(id: string, params: {
    title?: string
    description?: string
    settings?: Record<string, unknown>
    password?: string | null
    questions?: Question[]
  }) {
    const res = await surveyApi.update(id, params)
    currentSurvey.value = res.data
    currentQuestions.value = res.data.questions || []
    return res.data
  }

  // 删除问卷
  async function deleteSurvey(id: string) {
    await surveyApi.delete(id)
    showToast('问卷已删除', 'success')
    // 从列表中移除
    surveyList.value = surveyList.value.filter(s => s.id !== id)
    totalSurveys.value--
  }

  // 发布问卷
  async function publishSurvey(id: string) {
    const res = await surveyApi.publish(id)
    showToast('问卷发布成功', 'success')
    // 更新列表中的状态
    const item = surveyList.value.find(s => s.id === id)
    if (item) {
      item.status = 'collecting'
      item.published_at = res.data.published_at
    }
    if (currentSurvey.value?.id === id) {
      currentSurvey.value.status = 'collecting'
    }
    return res.data
  }

  // 停止收集
  async function closeSurvey(id: string) {
    await surveyApi.close(id)
    showToast('已停止收集', 'success')
    const item = surveyList.value.find(s => s.id === id)
    if (item) item.status = 'closed'
    if (currentSurvey.value?.id === id) {
      currentSurvey.value.status = 'closed'
    }
  }

  // 复制问卷
  async function duplicateSurvey(id: string) {
    const res = await surveyApi.duplicate(id)
    showToast('问卷已复制', 'success')
    // 将新问卷添加到列表
    surveyList.value.unshift({
      id: res.data.id,
      title: res.data.title,
      status: 'draft',
      response_count: 0,
      question_count: res.data.questions?.length || 0,
      published_at: null,
      expired_at: res.data.expired_at,
      created_at: res.data.created_at,
      updated_at: res.data.updated_at,
    })
    totalSurveys.value++
    return res.data
  }

  // 更新本地题目列表（编辑器用）
  function updateLocalQuestions(questions: Question[]) {
    currentQuestions.value = questions
  }

  // 重置状态
  function resetCurrent() {
    currentSurvey.value = null
    currentQuestions.value = []
  }

  return {
    surveyList,
    totalSurveys,
    currentPage,
    pageSize,
    listLoading,
    currentSurvey,
    currentQuestions,
    detailLoading,
    fetchList,
    fetchDetail,
    createSurvey,
    updateSurvey,
    deleteSurvey,
    publishSurvey,
    closeSurvey,
    duplicateSurvey,
    updateLocalQuestions,
    resetCurrent,
  }
})
