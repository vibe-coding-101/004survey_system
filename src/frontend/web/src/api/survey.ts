import request, { type ApiResponse, type PaginatedData } from './request'

// 问卷相关类型定义
export interface Survey {
  id: string
  title: string
  description: string
  status: 'draft' | 'collecting' | 'closed'
  share_code: string
  password: string | null
  settings: SurveySettings
  response_limit: number | null
  expired_at: string | null
  response_count: number
  question_count: number
  published_at: string | null
  questions: Question[]
  created_at: string
  updated_at: string
}

export interface SurveySettings {
  theme_color: string
  brand_logo_url: string | null
  thank_you_message: string
  thank_you_redirect_url: string | null
}

export interface Question {
  id?: string
  sort_order: number
  question_type: 'radio' | 'checkbox' | 'text' | 'rating' | 'select'
  title: string
  options: QuestionOption[]
  required: boolean
  settings: Record<string, unknown>
}

export interface QuestionOption {
  id: string
  content: string
}

export interface SurveyListItem {
  id: string
  title: string
  status: 'draft' | 'collecting' | 'closed'
  share_code?: string
  response_count: number
  question_count: number
  published_at: string | null
  expired_at: string | null
  created_at: string
  updated_at: string
}

export interface CreateSurveyParams {
  title: string
  description?: string
}

export interface UpdateSurveyParams {
  title?: string
  description?: string
  settings?: Partial<SurveySettings>
  password?: string | null
  response_limit?: number | null
  expired_at?: string | null
  questions?: Question[]
}

export interface SurveyListParams {
  page?: number
  page_size?: number
  status?: 'draft' | 'collecting' | 'closed'
  keyword?: string
  sort_by?: 'created_at' | 'updated_at' | 'response_count'
  sort_order?: 'asc' | 'desc'
}

export interface PublishInfo {
  share_code: string
  share_url: string
  qr_code_url: string
  miniapp_qr_code_url: string
}

// 公开接口类型
export interface PublicSurvey {
  title: string
  description: string
  status: string
  has_password: boolean
  brand_logo_url: string | null
  theme_color: string
  questions: Question[]
}

export interface SubmitSurveyParams {
  answers: Array<{
    question_id: string
    value: string | string[] | number
  }>
  duration_seconds: number
  password?: string
}

export interface SubmitResult {
  thank_you_message: string
  redirect_url: string | null
}

// 问卷 API
export const surveyApi = {
  // 创建问卷
  create(params: CreateSurveyParams) {
    return request.post<unknown, ApiResponse<Survey>>('/surveys', params)
  },

  // 获取问卷列表
  getList(params?: SurveyListParams) {
    return request.get<unknown, ApiResponse<PaginatedData<SurveyListItem>>>('/surveys', { params })
  },

  // 获取问卷详情
  getDetail(id: string) {
    return request.get<unknown, ApiResponse<Survey>>(`/surveys/${id}`)
  },

  // 更新问卷
  update(id: string, params: UpdateSurveyParams) {
    return request.put<unknown, ApiResponse<Survey>>(`/surveys/${id}`, params)
  },

  // 删除问卷
  delete(id: string) {
    return request.delete<unknown, ApiResponse<null>>(`/surveys/${id}`)
  },

  // 发布问卷
  publish(id: string) {
    return request.post<unknown, ApiResponse<{
      id: string
      status: string
      share_code: string
      share_url: string
      qr_code_url: string
      published_at: string
    }>>(`/surveys/${id}/publish`)
  },

  // 停止收集
  close(id: string) {
    return request.post<unknown, ApiResponse<{ id: string; status: string }>>(`/surveys/${id}/close`)
  },

  // 复制问卷
  duplicate(id: string) {
    return request.post<unknown, ApiResponse<Survey>>(`/surveys/${id}/duplicate`)
  },

  // 获取发布信息
  getPublishInfo(id: string) {
    return request.get<unknown, ApiResponse<PublishInfo>>(`/surveys/${id}/publish-info`)
  },

  // --- 公开接口 ---

  // 获取问卷填写信息（公开）
  getPublicSurvey(shareCode: string) {
    return request.get<unknown, ApiResponse<PublicSurvey>>(`/public/surveys/${shareCode}`)
  },

  // 密码校验
  verifyPassword(shareCode: string, password: string) {
    return request.post<unknown, ApiResponse<{ verified: boolean; survey: PublicSurvey }>>(
      `/public/surveys/${shareCode}/verify`,
      { password }
    )
  },

  // 提交问卷
  submitSurvey(shareCode: string, params: SubmitSurveyParams) {
    return request.post<unknown, ApiResponse<SubmitResult>>(
      `/public/surveys/${shareCode}/submit`,
      params
    )
  },
}
