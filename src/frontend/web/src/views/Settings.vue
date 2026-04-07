<template>
  <div class="max-w-2xl mx-auto animate-fade-in">
    <h1 class="text-2xl font-bold text-gray-900 mb-6">个人设置</h1>

    <!-- 基本信息 -->
    <div class="bg-white rounded-lg border border-gray-200 shadow-sm p-6 mb-6">
      <h2 class="text-base font-semibold text-gray-800 mb-4">基本信息</h2>
      <div class="space-y-4">
        <div>
          <label class="block text-sm text-gray-600 mb-1">邮箱</label>
          <div class="text-sm text-gray-400">{{ userStore.userInfo?.email || '未绑定' }}</div>
        </div>
        <div>
          <label class="block text-sm text-gray-600 mb-1">昵称</label>
          <div class="flex gap-3">
            <input
              v-model="nickname"
              type="text"
              maxlength="50"
              class="flex-1 h-10 px-3 border border-gray-200 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
              placeholder="输入昵称"
            />
            <button
              :disabled="nickname === userStore.nickname || saving"
              class="h-10 px-5 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              @click="handleUpdateNickname"
            >
              {{ saving ? '保存中...' : '保存' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 修改密码 -->
    <div class="bg-white rounded-lg border border-gray-200 shadow-sm p-6 mb-6">
      <h2 class="text-base font-semibold text-gray-800 mb-4">修改密码</h2>
      <div class="space-y-4">
        <div>
          <label class="block text-sm text-gray-600 mb-1">当前密码</label>
          <input
            v-model="passwordForm.old_password"
            type="password"
            class="w-full h-10 px-3 border border-gray-200 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            placeholder="输入当前密码"
          />
        </div>
        <div>
          <label class="block text-sm text-gray-600 mb-1">新密码</label>
          <input
            v-model="passwordForm.new_password"
            type="password"
            class="w-full h-10 px-3 border border-gray-200 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            placeholder="8-32位，需包含字母和数字"
          />
        </div>
        <div>
          <label class="block text-sm text-gray-600 mb-1">确认新密码</label>
          <input
            v-model="passwordForm.confirm_password"
            type="password"
            class="w-full h-10 px-3 border border-gray-200 rounded-md text-sm focus:border-primary-500 focus:ring-2 focus:ring-primary-500/15 outline-none transition-all"
            placeholder="再次输入新密码"
          />
        </div>
        <button
          :disabled="!canChangePassword || changingPassword"
          class="h-10 px-5 bg-gradient-primary text-white rounded-md text-sm font-medium hover:shadow-md disabled:opacity-50 disabled:cursor-not-allowed transition-all"
          @click="handleChangePassword"
        >
          {{ changingPassword ? '修改中...' : '修改密码' }}
        </button>
      </div>
    </div>

    <!-- 退出登录 -->
    <div class="bg-white rounded-lg border border-gray-200 shadow-sm p-6">
      <h2 class="text-base font-semibold text-gray-800 mb-2">账号操作</h2>
      <p class="text-sm text-gray-500 mb-4">退出当前账号，将返回登录页面。</p>
      <button
        class="h-10 px-5 border border-error-300 text-error-600 rounded-md text-sm font-medium hover:bg-error-50 transition-all"
        @click="handleLogout"
      >
        退出登录
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { authApi } from '@/api/auth'
import request from '@/api/request'
import { showToast } from '@/api/request'

const router = useRouter()
const userStore = useUserStore()

const nickname = ref(userStore.nickname)
const saving = ref(false)
const changingPassword = ref(false)

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

const canChangePassword = computed(() => {
  return (
    passwordForm.old_password.length >= 1 &&
    passwordForm.new_password.length >= 8 &&
    passwordForm.new_password === passwordForm.confirm_password
  )
})

async function handleUpdateNickname() {
  saving.value = true
  try {
    const res = await request.put('/users/me', { nickname: nickname.value })
    userStore.updateUserInfo(res.data)
    showToast('昵称修改成功', 'success')
  } catch {
    // 错误由拦截器处理
  } finally {
    saving.value = false
  }
}

async function handleChangePassword() {
  if (passwordForm.new_password !== passwordForm.confirm_password) {
    showToast('两次输入的密码不一致', 'error')
    return
  }
  changingPassword.value = true
  try {
    await authApi.changePassword({
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password,
    })
    showToast('密码修改成功', 'success')
    passwordForm.old_password = ''
    passwordForm.new_password = ''
    passwordForm.confirm_password = ''
  } catch {
    // 错误由拦截器处理
  } finally {
    changingPassword.value = false
  }
}

function handleLogout() {
  userStore.logout()
  router.push({ name: 'Login' })
}
</script>
