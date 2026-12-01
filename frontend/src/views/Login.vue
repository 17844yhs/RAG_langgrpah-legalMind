<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const username = ref('')
const password = ref('')
const captchaCode = ref('')
const captchaId = ref('')
const captchaImage = ref('')
const error = ref('')
const loading = ref(false)

async function refreshCaptcha() {
  try {
    const c = await auth.getCaptcha()
    captchaId.value = c.captcha_id
    captchaImage.value = c.image
  } catch (e) {
    error.value = e.response?.data?.detail || '验证码加载失败，请稍后重试'
  } finally {
    captchaCode.value = ''
  }
}
refreshCaptcha()

async function handleLogin() {
  error.value = ''
  if (!username.value || !password.value) {
    error.value = '请填写用户名和密码'
    return
  }
  if (!captchaCode.value) {
    error.value = '请输入验证码'
    return
  }
  loading.value = true
  try {
    await auth.login({
      username: username.value,
      password: password.value,
      captcha_id: captchaId.value,
      captcha_code: captchaCode.value,
    })
    const redirect = route.query.redirect || '/'
    router.push(redirect)
  } catch (e) {
    error.value = e.response?.data?.detail || '登录失败，请重试'
    await refreshCaptcha()   // 验证码一次性消费：任何失败都要换新题
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-badge">H</div>
      <h2 class="auth-title mb-1.5">欢迎回来</h2>
      <p class="text-sm text-center mb-7" :style="{ color: 'var(--text-secondary)' }">登录 Hermsgx 数字员工平台</p>

      <form @submit.prevent="handleLogin" class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">用户名</label>
          <input v-model="username" type="text" placeholder="请输入用户名" class="auth-input" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">密码</label>
          <input v-model="password" type="password" placeholder="请输入密码" class="auth-input" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">验证码</label>
          <div class="flex gap-2">
            <input v-model="captchaCode" type="text" maxlength="4" placeholder="不区分大小写" class="auth-input flex-1 min-w-0" />
            <img
              v-if="captchaImage"
              :src="captchaImage"
              alt="验证码"
              title="看不清？点击刷新"
              class="auth-captcha-img"
              @click="refreshCaptcha"
            />
          </div>
        </div>

        <div v-if="error" class="auth-error">{{ error }}</div>

        <button type="submit" :disabled="loading" class="auth-btn">
          {{ loading ? '登录中...' : '登 录' }}
        </button>
      </form>

      <p class="text-sm text-center mt-6" :style="{ color: 'var(--text-secondary)' }">
        还没有账号？
        <router-link to="/register" class="font-medium hover:underline" :style="{ color: 'var(--primary-light)' }">立即注册</router-link>
      </p>
    </div>
  </div>
</template>