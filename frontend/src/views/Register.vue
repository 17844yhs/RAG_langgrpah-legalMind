<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

const username = ref('')
const email = ref('')
const password = ref('')
const nickname = ref('')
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

async function handleRegister() {
  error.value = ''
  if (!username.value || !email.value || !password.value) {
    error.value = '请填写所有必填字段'
    return
  }
  if (!captchaCode.value) {
    error.value = '请输入验证码'
    return
  }
  loading.value = true
  try {
    await auth.register({
      username: username.value,
      email: email.value,
      password: password.value,
      nickname: nickname.value,
      captcha_id: captchaId.value,
      captcha_code: captchaCode.value,
    })
    router.push('/chat')
  } catch (e) {
    error.value = e.response?.data?.detail || '注册失败，请重试'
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
      <h2 class="auth-title mb-1.5">创建账号</h2>
      <p class="text-sm text-center mb-7" :style="{ color: 'var(--text-secondary)' }">注册 Hermsgx 数字员工平台</p>

      <form @submit.prevent="handleRegister" class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">用户名 <span class="text-red-500">*</span></label>
          <input v-model="username" type="text" placeholder="请输入用户名" class="auth-input" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">邮箱 <span class="text-red-500">*</span></label>
          <input v-model="email" type="email" placeholder="请输入邮箱" class="auth-input" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">密码 <span class="text-red-500">*</span></label>
          <input v-model="password" type="password" placeholder="请输入密码" class="auth-input" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">昵称</label>
          <input v-model="nickname" type="text" placeholder="选填" class="auth-input" />
        </div>

        <div>
          <label class="block text-sm font-medium mb-1.5" :style="{ color: 'var(--text)' }">验证码 <span class="text-red-500">*</span></label>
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
          {{ loading ? '注册中...' : '注 册' }}
        </button>
      </form>

      <p class="text-sm text-center mt-6" :style="{ color: 'var(--text-secondary)' }">
        已有账号？<router-link to="/login" class="font-medium hover:underline" :style="{ color: 'var(--primary-light)' }">立即登录</router-link>
      </p>
    </div>
  </div>
</template>