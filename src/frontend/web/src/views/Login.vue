<template>
  <div class="min-h-screen flex">
    <!-- 左侧品牌区域 -->
    <div class="hidden lg:flex lg:w-1/2 bg-gradient-header items-center justify-center p-12 relative overflow-hidden">
      <div class="text-center text-white z-10">
        <h1 class="text-4xl font-bold mb-4">问卷调查系统</h1>
        <p class="text-lg opacity-80">快速创建问卷，高效收集数据</p>
        <div class="mt-8 flex justify-center gap-8 text-sm opacity-70">
          <div class="text-center">
            <div class="text-3xl font-bold mb-1">5+</div>
            <div>题型支持</div>
          </div>
          <div class="text-center">
            <div class="text-3xl font-bold mb-1">实时</div>
            <div>数据分析</div>
          </div>
          <div class="text-center">
            <div class="text-3xl font-bold mb-1">多端</div>
            <div>数据同步</div>
          </div>
        </div>
      </div>
      <!-- 装饰性圆形 -->
      <div class="absolute -top-20 -left-20 w-64 h-64 rounded-full bg-white/5" />
      <div class="absolute -bottom-32 -right-32 w-96 h-96 rounded-full bg-white/5" />
    </div>

    <!-- 右侧登录/注册表单 -->
    <div class="flex-1 flex items-center justify-center p-6 sm:p-12">
      <div class="w-full max-w-md">
        <!-- Logo（移动端显示） -->
        <div class="lg:hidden text-center mb-8">
          <div class="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-gradient-primary text-white font-bold text-xl mb-3">
            S
          </div>
          <h1 class="text-2xl font-bold text-gray-900">问卷调查系统</h1>
        </div>

        <!-- Tab 切换 -->
        <div class="flex border-b border-gray-200 mb-6">
          <button
            :class="['flex-1 pb-3 text-sm font-medium border-b-2 transition-colors',
              activeTab === 'login' ? 'border-primary-600 text-primary-600' : 'border-transparent text-gray-500 hover:text-gray-700']"
            @click="activeTab = 'login'"
          >
            登录
          </button>
          <button
            :class="['flex-1 pb-3 text-sm font-medium border-b-2 transition-colors',
              activeTab === 'register' ? 'border-primary-600 text-primary-600' : 'border-transparent text-gray-500 hover:text-gray-700']"
            @click="activeTab = 'register'"
          >
            注册
          </button>
        </div>

        <!-- 登录表单 -->
        <form v-if="activeTab === 'login'" @submit.prevent="handleLogin" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">邮箱</label>
            <input
              v-model="loginForm.email"
              type="email"
              required
              placeholder="请输入邮箱"
              class="w-full h-10 px-3 border border-gray-300 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">密码</label>
            <input
              v-model="loginForm.password"
              type="password"
              required
              placeholder="请输入密码"
              class="w-full h-10 px-3 border border-gray-300 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            />
          </div>
          <button
            type="submit"
            :disabled="loading"
            class="w-full h-10 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md active:scale-[0.97] transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {{ loading ? '登录中...' : '登录' }}
          </button>
          <div class="text-center">
            <button
              type="button"
              class="text-sm text-primary-600 hover:underline"
              @click="activeTab = 'register'"
            >
              还没有账号？立即注册
            </button>
          </div>
        </form>

        <!-- 注册表单 -->
        <form v-if="activeTab === 'register'" @submit.prevent="handleRegister" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">昵称</label>
            <input
              v-model="registerForm.nickname"
              type="text"
              required
              placeholder="请输入昵称"
              class="w-full h-10 px-3 border border-gray-300 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">邮箱</label>
            <input
              v-model="registerForm.email"
              type="email"
              required
              placeholder="请输入邮箱"
              class="w-full h-10 px-3 border border-gray-300 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">验证码</label>
            <div class="flex gap-2">
              <input
                v-model="registerForm.verification_code"
                type="text"
                required
                maxlength="6"
                placeholder="6位验证码"
                class="flex-1 h-10 px-3 border border-gray-300 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
              />
              <button
                type="button"
                :disabled="countdown > 0"
                class="h-10 px-4 border border-primary-600 text-primary-600 rounded-md text-sm whitespace-nowrap hover:bg-primary-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                @click="handleSendCode"
              >
                {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
              </button>
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">密码</label>
            <input
              v-model="registerForm.password"
              type="password"
              required
              placeholder="8-32位密码"
              class="w-full h-10 px-3 border border-gray-300 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            />
          </div>
          <button
            type="submit"
            :disabled="loading"
            class="w-full h-10 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md active:scale-[0.97] transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {{ loading ? '注册中...' : '注册' }}
          </button>
          <div class="text-center">
            <button
              type="button"
              class="text-sm text-primary-600 hover:underline"
              @click="activeTab = 'login'"
            >
              已有账号？立即登录
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { showToast } from '@/api/request'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const activeTab = ref<'login' | 'register'>('login')
const loading = ref(false)
const countdown = ref(0)

// 登录表单
const loginForm = reactive({
  email: '',
  password: '',
})

// 注册表单
const registerForm = reactive({
  email: '',
  password: '',
  nickname: '',
  verification_code: '',
})

// 登录
async function handleLogin() {
  loading.value = true
  try {
    await userStore.login(loginForm.email, loginForm.password)
    showToast('登录成功', 'success')
    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } catch {
    // 错误由拦截器处理
  } finally {
    loading.value = false
  }
}

// 注册
async function handleRegister() {
  loading.value = true
  try {
    await userStore.register(registerForm)
    showToast('注册成功', 'success')
    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } catch {
    // 错误由拦截器处理
  } finally {
    loading.value = false
  }
}

// 发送验证码
async function handleSendCode() {
  if (!registerForm.email) {
    showToast('请输入邮箱', 'warning')
    return
  }
  try {
    await userStore.sendVerification(registerForm.email, 'register')
    // 启动倒计时
    countdown.value = 60
    const timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) clearInterval(timer)
    }, 1000)
  } catch {
    // 错误由拦截器处理
  }
}
</script>
