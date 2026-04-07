import request, { type ApiResponse, type PaginatedData } from './request'

// 统计相关类型定义
export interface StatsOverview {
  total_responses: number
  completion_rate: number
  avg_duration_seconds: number
  today_responses: number
  week_responses: number
  daily_trend: Array<{
    date: string
    count: number
  }>
}

export interface QuestionStats {
  question_id: string
  title: string
  question_type: 'radio' | 'checkbox' | 'text' | 'rating' | 'select'
  response_count: number
  stats: OptionStats | RatingStats | TextStats
}

export interface OptionStats {
  option_counts: Array<{
    option_id: string
    content: string
    count: number
    percentage: number
  }>
}

export interface RatingStats {
  avg_score: number
  score_distribution: Array<{
    score: number
    count: number
  }>
}

export interface TextStats {
  recent_answers: string[]
}

export interface ResponseItem {
  id: string
  ip_address: string
  duration_seconds: number
  submitted_at: string
  answers_preview: Record<string, string | number>
}

export interface ResponseDetail {
  id: string
  survey_id: string
  duration_seconds: number
  submitted_at: string
  answers: Array<{
    question_id: string
    question_title: string
    question_type: string
    value: string | number
    value_display: string
  }>
}

export interface ResponseListParams {
  page?: number
  page_size?: number
  start_date?: string
  end_date?: string
}

// 统计 API
export const statisticsApi = {
  // 统计概览
  getOverview(surveyId: string) {
    return request.get<unknown, ApiResponse<StatsOverview>>(
      `/surveys/${surveyId}/stats/overview`
    )
  },

  // 题目统计
  getQuestionStats(surveyId: string) {
    return request.get<unknown, ApiResponse<{ questions: QuestionStats[] }>>(
      `/surveys/${surveyId}/stats/questions`
    )
  },

  // 答卷列表
  getResponses(surveyId: string, params?: ResponseListParams) {
    return request.get<unknown, ApiResponse<PaginatedData<ResponseItem>>>(
      `/surveys/${surveyId}/responses`,
      { params }
    )
  },

  // 答卷详情
  getResponseDetail(surveyId: string, responseId: string) {
    return request.get<unknown, ApiResponse<ResponseDetail>>(
      `/surveys/${surveyId}/responses/${responseId}`
    )
  },

  // 导出数据
  exportData(surveyId: string, format: 'xlsx' | 'csv' = 'xlsx', params?: {
    start_date?: string
    end_date?: string
  }) {
    return request.get(`/surveys/${surveyId}/export`, {
      params: { format, ...params },
      responseType: 'blob',
    })
  },
}
