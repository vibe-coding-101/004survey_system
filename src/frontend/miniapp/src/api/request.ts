import Taro from '@tarojs/taro'

const BASE_URL = process.env.TARO_APP_API_BASE_URL || 'http://localhost:8000/api/v1'

// 统一响应结构
interface ApiResponse<T = unknown> {
  code: number
  message: string
  data: T
}

// 小程序 HTTP 请求封装
function request<T>(
  options: {
    url: string
    method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
    data?: unknown
    header?: Record<string, string>
  }
): Promise<ApiResponse<T>> {
  const token = Taro.getStorageSync('access_token')

  return new Promise((resolve, reject) => {
    Taro.request({
      url: `${BASE_URL}${options.url}`,
      method: options.method || 'GET',
      data: options.data,
      header: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.header,
      },
      success: (res) => {
        const data = res.data as ApiResponse<T>

        if (data.code >= 400) {
          // 业务错误
          Taro.showToast({ title: data.message || '请求失败', icon: 'none' })
          reject(new Error(data.message))
          return
        }

        resolve(data)
      },
      fail: (err) => {
        Taro.showToast({ title: '网络请求失败', icon: 'none' })
        reject(err)
      },
    })
  })
}

// Token 刷新
async function refreshToken(): Promise<boolean> {
  const refreshTokenValue = Taro.getStorageSync('refresh_token')
  if (!refreshTokenValue) return false

  try {
    const res = await request<{
      access_token: string
      refresh_token: string
    }>({
      url: '/auth/refresh',
      method: 'POST',
      data: { refresh_token: refreshTokenValue },
    })
    Taro.setStorageSync('access_token', res.data.access_token)
    Taro.setStorageSync('refresh_token', res.data.refresh_token)
    return true
  } catch {
    Taro.removeStorageSync('access_token')
    Taro.removeStorageSync('refresh_token')
    return false
  }
}

export { request, refreshToken, BASE_URL }
export type { ApiResponse }
