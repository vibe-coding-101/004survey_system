import axios, { type AxiosInstance, type AxiosResponse, type InternalAxiosRequestConfig } from 'axios'
import router from '@/router'

// API 统一响应结构
export interface ApiResponse<T = unknown> {
  code: number
  message: string
  data: T
}

// 分页响应结构
export interface PaginatedData<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// 创建 Axios 实例
const request: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Token 刷新状态管理
let isRefreshing = false
let failedQueue: Array<{
  resolve: (token: string) => void
  reject: (error: unknown) => void
}> = []

// 处理等待队列
function processQueue(error: unknown, token: string | null = null) {
  failedQueue.forEach(({ resolve, reject }) => {
    if (error) {
      reject(error)
    } else {
      resolve(token!)
    }
  })
  failedQueue = []
}

// 请求拦截器：自动注入 Token
request.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const accessToken = localStorage.getItem('access_token')
    if (accessToken && config.headers) {
      config.headers.Authorization = `Bearer ${accessToken}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截器：统一错误处理 + Token 自动刷新
request.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => {
    const { code, message } = response.data

    // 业务错误码处理
    if (code >= 400) {
      handleBusinessError(code, message)
      return Promise.reject(new Error(message))
    }

    return response.data as unknown as AxiosResponse
  },
  async (error) => {
    const originalRequest = error.config

    // 401 处理
    if (error.response?.status === 401) {
      // 登录/注册接口的 401 是业务错误，直接提示
      const isAuthEndpoint = originalRequest.url?.includes('/auth/login') ||
        originalRequest.url?.includes('/auth/register')
      if (isAuthEndpoint) {
        showToast(error.response?.data?.message || '邮箱或密码错误', 'error')
        return Promise.reject(error)
      }

      // Token 过期，尝试刷新
      if (!originalRequest._retry) {
        const refreshToken = localStorage.getItem('refresh_token')

        if (!refreshToken) {
          // 无 refresh token，直接跳转登录
          clearAuthAndRedirect()
          return Promise.reject(error)
        }

        if (isRefreshing) {
          // 正在刷新中，加入等待队列
          return new Promise((resolve, reject) => {
            failedQueue.push({
              resolve: (token: string) => {
                originalRequest.headers.Authorization = `Bearer ${token}`
                resolve(request(originalRequest))
              },
              reject,
            })
          })
        }

        originalRequest._retry = true
        isRefreshing = true

        try {
          const res = await axios.post<ApiResponse<{
            access_token: string
            refresh_token: string
          }>>(
            `${import.meta.env.VITE_API_BASE_URL || '/api/v1'}/auth/refresh`,
            { refresh_token: refreshToken }
          )

          const { access_token, refresh_token } = res.data.data
          localStorage.setItem('access_token', access_token)
          localStorage.setItem('refresh_token', refresh_token)

          processQueue(null, access_token)
          originalRequest.headers.Authorization = `Bearer ${access_token}`
          return request(originalRequest)
        } catch (refreshError) {
          processQueue(refreshError, null)
          clearAuthAndRedirect()
          return Promise.reject(refreshError)
        } finally {
          isRefreshing = false
        }
      }

      // 其他 HTTP 错误
      const status = error.response?.status
      const message = error.response?.data?.message || '网络请求失败'
      handleHttpError(status, message)
      return Promise.reject(error)
    }
  }
)

// 业务错误码处理
function handleBusinessError(code: number, message: string) {
  switch (code) {
    case 40101:
    case 40102:
    case 40103:
      // Token 相关错误，由响应拦截器的 401 逻辑处理
      break
    case 40301:
      showToast('无权限执行此操作', 'error')
      break
    case 40401:
      showToast('请求的资源不存在', 'error')
      break
    case 40901:
      showToast('您已填写过此问卷', 'warning')
      break
    default:
      showToast(message || '操作失败', 'error')
  }
}

// HTTP 状态码错误处理
function handleHttpError(status: number | undefined, message: string) {
  switch (status) {
    case 400:
      showToast(message || '请求参数错误', 'error')
      break
    case 403:
      showToast('无权限访问', 'error')
      break
    case 404:
      showToast('请求的资源不存在', 'error')
      break
    case 429:
      showToast('操作过于频繁，请稍后再试', 'warning')
      break
    case 500:
      showToast('服务器内部错误，请稍后重试', 'error')
      break
    default:
      showToast(message, 'error')
  }
}

// 清除认证信息并跳转登录
function clearAuthAndRedirect() {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  localStorage.removeItem('user_info')
  router.push({ name: 'Login' })
}

// 简易 Toast 提示（全局使用）
export function showToast(message: string, type: 'success' | 'error' | 'warning' | 'info' = 'info') {
  const colors = {
    success: { bg: '#DCFCE7', text: '#16A34A', icon: '✓' },
    error: { bg: '#FEE2E2', text: '#DC2626', icon: '✕' },
    warning: { bg: '#FEF3C7', text: '#D97706', icon: '!' },
    info: { bg: '#DBEAFE', text: '#2563EB', icon: 'i' },
  }
  const c = colors[type]

  const toast = document.createElement('div')
  toast.className = 'fixed top-4 left-1/2 -translate-x-1/2 z-[9999] animate-slide-down'
  const inner = document.createElement('div')
  inner.style.cssText = `background:${c.bg};color:${c.text};padding:12px 16px;border-radius:8px;font-size:14px;
                max-width:400px;display:flex;align-items:center;gap:8px;box-shadow:0 4px 6px -1px rgba(0,0,0,0.1)`
  const iconSpan = document.createElement('span')
  iconSpan.style.fontWeight = 'bold'
  iconSpan.textContent = c.icon
  const msgSpan = document.createElement('span')
  msgSpan.textContent = message
  inner.appendChild(iconSpan)
  inner.appendChild(msgSpan)
  toast.appendChild(inner)
  document.body.appendChild(toast)
  setTimeout(() => {
    toast.style.transition = 'opacity 200ms ease-in'
    toast.style.opacity = '0'
    setTimeout(() => toast.remove(), 200)
  }, 3000)
}

export default request
