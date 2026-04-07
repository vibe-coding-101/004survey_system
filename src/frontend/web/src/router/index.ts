import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/stores/user'

// 路由配置
const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false, title: '登录' },
  },
  {
    path: '/',
    component: () => import('@/components/Navbar.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '工作台' },
      },
      {
        path: 'survey/create',
        name: 'SurveyCreate',
        component: () => import('@/views/SurveyEditor.vue'),
        meta: { title: '创建问卷' },
      },
      {
        path: 'survey/:id/edit',
        name: 'SurveyEdit',
        component: () => import('@/views/SurveyEditor.vue'),
        meta: { title: '编辑问卷' },
      },
      {
        path: 'survey/:id/analysis',
        name: 'DataAnalysis',
        component: () => import('@/views/DataAnalysis.vue'),
        meta: { title: '数据分析' },
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/Settings.vue'),
        meta: { title: '个人设置' },
      },
    ],
  },
  {
    // 公开页面：问卷填写，无需登录
    path: '/fill/:shareCode',
    name: 'SurveyFill',
    component: () => import('@/views/SurveyFill.vue'),
    meta: { requiresAuth: false, title: '填写问卷' },
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 全局前置守卫
router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()
  const requiresAuth = to.meta.requiresAuth !== false

  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - 问卷调查系统`
  }

  if (requiresAuth && !userStore.isLoggedIn) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

export default router
