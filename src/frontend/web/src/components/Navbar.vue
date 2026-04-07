<template>
  <div class="flex min-h-screen bg-gray-100">
    <!-- 侧边栏 -->
    <Sidebar :collapsed="sidebarCollapsed" @toggle="sidebarCollapsed = !sidebarCollapsed" />

    <!-- 主内容区域 -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- 顶部栏 -->
      <header class="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-6">
        <div class="flex items-center gap-4">
          <button
            class="md:hidden p-2 text-gray-500 hover:text-gray-700"
            @click="sidebarCollapsed = !sidebarCollapsed"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
        </div>

        <!-- 用户信息 -->
        <div class="flex items-center gap-3">
          <span class="text-sm text-gray-500">{{ userStore.nickname }}</span>
          <div class="w-8 h-8 rounded-full bg-gradient-header flex items-center justify-center text-white text-sm font-medium">
            {{ userStore.nickname.charAt(0) }}
          </div>
          <button
            class="text-sm text-gray-500 hover:text-error-600 ml-2"
            @click="handleLogout"
          >
            退出
          </button>
        </div>
      </header>

      <!-- 页面内容 -->
      <main class="flex-1 p-6 overflow-auto">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import Sidebar from './Sidebar.vue'

const router = useRouter()
const userStore = useUserStore()
const sidebarCollapsed = ref(false)

function handleLogout() {
  userStore.logout()
  router.push({ name: 'Login' })
}
</script>
