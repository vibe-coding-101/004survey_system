<template>
  <aside
    :class="[
      'bg-gray-900 text-gray-400 flex flex-col transition-all duration-200 z-30',
      collapsed ? 'w-16' : 'w-60',
      'hidden md:flex',
      mobileOpen ? 'fixed inset-y-0 left-0 z-50 flex' : '',
    ]"
  >
    <!-- Logo 区域 -->
    <div class="h-16 flex items-center px-4 border-b border-gray-700/50">
      <div class="flex items-center gap-2 overflow-hidden">
        <div class="w-8 h-8 rounded-lg bg-gradient-primary flex items-center justify-center text-white font-bold text-sm flex-shrink-0">
          S
        </div>
        <span v-if="!collapsed" class="text-white font-semibold text-sm whitespace-nowrap">问卷调查系统</span>
      </div>
    </div>

    <!-- 导航菜单 -->
    <nav class="flex-1 py-4 space-y-1 px-2">
      <router-link
        v-for="item in menuItems"
        :key="item.path"
        :to="item.path"
        :class="[
          'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-150',
          isActive(item.path)
            ? 'bg-primary-600/10 text-white'
            : 'text-gray-400 hover:text-white hover:bg-white/5',
        ]"
        @click="mobileOpen = false"
      >
        <!-- 选中态左侧竖条 -->
        <div
          v-if="isActive(item.path)"
          class="absolute left-0 w-[3px] h-5 bg-primary-600 rounded-r"
        />
        <component :is="item.icon" :class="['w-5 h-5 flex-shrink-0', isActive(item.path) ? 'text-primary-500' : '']" />
        <span v-if="!collapsed" class="whitespace-nowrap">{{ item.label }}</span>
      </router-link>
    </nav>

    <!-- 折叠按钮 -->
    <div class="p-2 border-t border-gray-700/50">
      <button
        class="w-full flex items-center justify-center p-2 rounded-lg text-gray-400 hover:text-white hover:bg-white/5 transition-colors"
        @click="$emit('toggle')"
      >
        <svg
          :class="['w-5 h-5 transition-transform', collapsed ? 'rotate-180' : '']"
          fill="none" stroke="currentColor" viewBox="0 0 24 24"
        >
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
        </svg>
      </button>
    </div>
  </aside>

  <!-- 移动端遮罩 -->
  <div
    v-if="mobileOpen"
    class="fixed inset-0 bg-black/50 z-40 md:hidden"
    @click="mobileOpen = false"
  />
</template>

<script setup lang="ts">
import { computed, h } from 'vue'
import { useRoute } from 'vue-router'

defineProps<{
  collapsed: boolean
}>()

defineEmits<{
  toggle: []
}>()

const route = useRoute()
const mobileOpen = defineModel<boolean>('mobileOpen', { default: false })

// SVG 图标组件
const IconDashboard = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6' })
    ])
  }
}


const IconSettings = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z' }),
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M15 12a3 3 0 11-6 0 3 3 0 016 0z' })
    ])
  }
}

// 菜单项
const menuItems = [
  { path: '/', label: '工作台', icon: IconDashboard },
  { path: '/settings', label: '个人设置', icon: IconSettings },
]

// 判断当前路由是否激活
const isActive = computed(() => {
  return (path: string) => {
    if (path === '/') return route.path === '/'
    return route.path.startsWith(path)
  }
})
</script>
