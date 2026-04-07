import { request, type ApiResponse } from './request'

// 类型定义
export interface Question {
  id: string
  sort_order: number
  question_type: 'radio' | 'checkbox' | 'text' | 'rating' | 'select'
  title: string
  options: Array<{ id: string; content: string }>
  required: boolean
  settings: Record<string, unknown>
}

export interface PublicSurvey {
  title: string
  description: string
  status: string
  has_password: boolean
  brand_logo_url: string | null
  theme_color: string
  questions: Question[]
}

export interface SubmitResult {
  thank_you_message: string
  redirect_url: string | null
}

// 小程序端问卷 API
export const surveyApi = {
  // 获取问卷填写信息
  getSurvey(shareCode: string) {
    return request<PublicSurvey>({
      url: `/public/surveys/${shareCode}`,
    })
  },

  // 密码校验
  verifyPassword(shareCode: string, password: string) {
    return request<{ verified: boolean; survey: PublicSurvey }>({
      url: `/public/surveys/${shareCode}/verify`,
      method: 'POST',
      data: { password },
    })
  },

  // 提交问卷
  submitSurvey(shareCode: string, answers: Array<{
    question_id: string
    value: string | string[] | number
  }>, durationSeconds: number, password?: string) {
    return request<SubmitResult>({
      url: `/public/surveys/${shareCode}/submit`,
      method: 'POST',
      data: {
        answers,
        duration_seconds: durationSeconds,
        password,
      },
    })
  },

  // 微信登录
  wechatLogin(code: string) {
    return request<{
      user: { id: string; nickname: string }
      access_token: string
      refresh_token: string
    }>({
      url: '/auth/wechat/login',
      method: 'POST',
      data: { code },
    })
  },
}
