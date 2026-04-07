import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi, type AuthData } from '@/api/auth'
import { showToast } from '@/api/request'

export const useUserStore = defineStore('user', () => {
  // 状态
  const userInfo = ref<{
    id: string
    email: string
    nickname: string
    avatar_url: string | null
    user_type: string
  } | null>(null)
  const accessToken = ref(localStorage.getItem('access_token') || '')
  const refreshToken = ref(localStorage.getItem('refresh_token') || '')

  // 计算属性
  const isLoggedIn = computed(() => !!accessToken.value)
  const nickname = computed(() => userInfo.value?.nickname || '用户')

  // 保存认证信息
  function saveAuthData(data: AuthData) {
    userInfo.value = data.user
    accessToken.value = data.access_token
    refreshToken.value = data.refresh_token
    localStorage.setItem('access_token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)
    localStorage.setItem('user_info', JSON.stringify(data.user))
  }

  // 从 localStorage 恢复用户信息
  function restoreFromStorage() {
    const stored = localStorage.getItem('user_info')
    if (stored) {
      try {
        userInfo.value = JSON.parse(stored)
      } catch {
        userInfo.value = null
      }
    }
  }

  // 初始化时恢复
  restoreFromStorage()

  // 登录
  async function login(email: string, password: string) {
    const res = await authApi.login({ email, password })
    saveAuthData(res.data)
    return res.data
  }

  // 注册
  async function register(params: {
    email: string
    password: string
    nickname: string
    verification_code: string
  }) {
    const res = await authApi.register(params)
    saveAuthData(res.data)
    return res.data
  }

  // 发送验证码
  async function sendVerification(email: string, purpose: 'register' | 'reset_password' = 'register') {
    await authApi.sendVerification({ email, purpose })
    showToast('验证码已发送', 'success')
  }

  // 微信登录
  async function wechatLogin(code: string) {
    const res = await authApi.wechatLogin({ code })
    saveAuthData(res.data)
    return res.data
  }

  // 退出登录
  function logout() {
    userInfo.value = null
    accessToken.value = ''
    refreshToken.value = ''
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user_info')
  }

  // 更新用户信息
  function updateUserInfo(info: Partial<typeof userInfo.value>) {
    if (userInfo.value) {
      userInfo.value = { ...userInfo.value, ...info }
      localStorage.setItem('user_info', JSON.stringify(userInfo.value))
    }
  }

  return {
    userInfo,
    accessToken,
    refreshToken,
    isLoggedIn,
    nickname,
    login,
    register,
    sendVerification,
    wechatLogin,
    logout,
    updateUserInfo,
    restoreFromStorage,
  }
})
