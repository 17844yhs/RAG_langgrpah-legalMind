import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import { useAuthStore } from './stores/auth'
import './style.css'

// ── 主题初始化：挂载前写 data-theme，避免暗色用户首帧闪白 ──
// 优先级：localStorage 手动选择 > 系统偏好；未手动选择时跟随系统实时变化
const savedTheme = localStorage.getItem('theme')
const systemDark = window.matchMedia('(prefers-color-scheme: dark)')
document.documentElement.dataset.theme = savedTheme || (systemDark.matches ? 'dark' : 'light')
systemDark.addEventListener('change', (e) => {
  if (!localStorage.getItem('theme')) {
    document.documentElement.dataset.theme = e.matches ? 'dark' : 'light'
  }
})

const app = createApp(App)
app.use(createPinia())
app.use(router)

// 初始化 auth 状态（从 localStorage 恢复）
const auth = useAuthStore()
auth.init()

app.mount('#app')