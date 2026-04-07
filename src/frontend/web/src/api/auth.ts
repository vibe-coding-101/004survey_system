import request, { type ApiResponse } from './request'

// 认证相关类型定义
export interface LoginParams {
  email: string
  password: string
}

export interface RegisterParams {
  email: string
  password: string
  nickname: string
  verification_code: string
}

export interface SendVerificationParams {
  email: string
  purpose: 'register' | 'reset_password'
}

export interface WechatLoginParams {
  code: string
  nickname?: string
  avatar_url?: string
}

export interface AuthData {
  user: {
    id: string
    email: string
    nickname: string
    avatar_url: string | null
    user_type: string
  }
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface PasswordResetParams {
  email: string
  verification_code: string
  new_password: string
}

export interface PasswordChangeParams {
  old_password: string
  new_password: string
}

// 认证 API
export const authApi = {
  // 邮箱登录
  login(params: LoginParams) {
    return request.post<unknown, ApiResponse<AuthData>>('/auth/login', params)
  },

  // 邮箱注册
  register(params: RegisterParams) {
    return request.post<unknown, ApiResponse<AuthData>>('/auth/register', params)
  },

  // 发送验证码
  sendVerification(params: SendVerificationParams) {
    return request.post<unknown, ApiResponse<null>>('/auth/send-verification', params)
  },

  // 微信登录
  wechatLogin(params: WechatLoginParams) {
    return request.post<unknown, ApiResponse<AuthData>>('/auth/wechat/login', params)
  },

  // 刷新 Token
  refreshToken(refresh_token: string) {
    return request.post<unknown, ApiResponse<{
      access_token: string
      refresh_token: string
      token_type: string
      expires_in: number
    }>>('/auth/refresh', { refresh_token })
  },

  // 重置密码
  resetPassword(params: PasswordResetParams) {
    return request.post<unknown, ApiResponse<null>>('/auth/password/reset', params)
  },

  // 修改密码
  changePassword(params: PasswordChangeParams) {
    return request.put<unknown, ApiResponse<null>>('/auth/password/change', params)
  },
}
