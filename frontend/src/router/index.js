import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    // 工作台为父路由：graphclaw / agents 作为嵌套子视图渲染在
    // Workbench 内容区（侧栏常驻，不整页跳转）
    path: '/',
    name: 'Workbench',
    component: () => import('../views/Workbench.vue'),
    children: [
      {
        path: 'graphclaw',
        name: 'GraphClaw',
        component: () => import('../views/GraphClaw.vue'),
      },
      {
        path: 'agents',
        name: 'Employees',
        component: () => import('../views/Employees.vue'),
      },
    ],
  },
  {
    path: '/legal',
    name: 'LegalHome',
    component: () => import('../views/Home.vue'),
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/Register.vue'),
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('../views/Chat.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/chat/:sessionId',
    name: 'ChatSession',
    component: () => import('../views/Chat.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/documents',
    name: 'Documents',
    component: () => import('../views/DocumentGenerate.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/cases',
    name: 'Cases',
    component: () => import('../views/CaseSearch.vue'),
  },
  {
    path: '/memory',
    name: 'Memory',
    component: () => import('../views/MemoryManage.vue'),
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 导航守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth && !token) {
    next({ name: 'Login' })
  } else if ((to.name === 'Login' || to.name === 'Register') && token) {
    next({ name: 'Workbench' })
  } else {
    next()
  }
})

export default router