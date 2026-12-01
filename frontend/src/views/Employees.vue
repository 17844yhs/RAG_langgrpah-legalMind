<script setup>
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()

// 固定编排数字员工名册：每个员工 = 代码开发的 LangGraph 编排体
// 整卡点击跳转专属工作台（不是开聊天框）
const employees = [
  {
    id: 'legal',
    initial: '法',
    name: '法律员工',
    role: 'AI Legal Associate',
    desc: '法律咨询 · 案例检索 · 文书生成 · HITL 追问式信息收集',
    stack: ['LangGraph 图编排', '6 节点 + 条件边', 'RAG 混合检索', '质量门控'],
    flow: ['意图识别', 'HITL 追问', '混合检索', '生成回答', '质量门控'],
    loop: true,          // 质量门控不达标回环生成
    online: true,
    to: '/legal',
  },
  {
    id: 'hr',
    initial: '人',
    name: 'HR 专员',
    role: 'AI HR Specialist',
    desc: '入离职流程答疑 · 制度查询 · 面试安排',
    stack: ['LangGraph 图编排', '规划中'],
    flow: ['制度问答', '流程引导', '工单流转'],
    online: false,
  },
  {
    id: 'finance',
    initial: '财',
    name: '财务助理',
    role: 'AI Finance Assistant',
    desc: '报销流程指引 · 发票查验 · 预算口径问答',
    stack: ['LangGraph 图编排', '规划中'],
    flow: ['报销指引', '发票查验', '口径问答'],
    online: false,
  },
  {
    id: 'it',
    initial: 'T',
    name: 'IT 服务台',
    role: 'AI IT Helpdesk',
    desc: '账号问题 · 常见故障自查 · 工单引导',
    stack: ['LangGraph 图编排', '规划中'],
    flow: ['故障自查', '工单引导'],
    online: false,
  },
]
</script>

<template>
  <div>
    <!-- Hero -->
    <section
      class="relative overflow-hidden"
      :style="{ background: 'linear-gradient(135deg, #0f2440 0%, #1a365d 50%, #2c5282 100%)' }"
    >
      <div class="absolute inset-0 opacity-[0.08]">
        <div class="absolute -top-24 -right-24 w-96 h-96 rounded-full border-[40px]" :style="{ borderColor: 'var(--accent)' }"></div>
        <div class="absolute -bottom-32 -left-32 w-[500px] h-[500px] rounded-full border-[60px]" :style="{ borderColor: 'var(--accent)' }"></div>
      </div>

      <div class="relative max-w-5xl mx-auto px-4 py-12 md:py-14 text-center">
        <h1 class="font-serif text-3xl md:text-4xl font-bold leading-tight text-white mb-4">
          员工名册
          <span :style="{ color: 'var(--accent-light)' }">· 代码编排的数字员工</span>
        </h1>
        <div class="w-20 h-0.5 mx-auto mb-4" :style="{ backgroundColor: 'var(--accent)' }"></div>
        <p class="text-sm md:text-base max-w-2xl mx-auto" :style="{ color: 'rgba(255,255,255,0.75)' }">
          每一位员工都是代码开发的 LangGraph 编排体——固定流程、深度调优、开箱即用。点击卡片进入专属工作台。
        </p>
      </div>
    </section>

    <!-- 名册网格：整卡可点击跳转 -->
    <section class="max-w-6xl mx-auto px-4 py-10">
      <div class="grid md:grid-cols-2 gap-4">
        <component
          :is="e.online ? 'router-link' : 'div'"
          v-for="e in employees"
          :key="e.id"
          :to="e.online && auth.isLoggedIn ? e.to : undefined"
          class="emp-card rounded-2xl border p-5 flex flex-col"
          :class="{ 'emp-card-link': e.online }"
          :style="{
            backgroundColor: 'var(--bg)',
            borderColor: e.online ? 'var(--primary-light)' : 'var(--border)',
            boxShadow: e.online ? 'var(--shadow-md)' : 'none'
          }"
        >
          <!-- 头部 -->
          <div class="flex items-start gap-3 mb-4">
            <div
              class="w-12 h-12 rounded-xl flex items-center justify-center text-white text-lg font-bold font-serif shrink-0"
              :style="{
                background: e.online ? 'linear-gradient(135deg, var(--primary), var(--primary-light))' : 'var(--bg-tertiary)',
                color: e.online ? '#fff' : 'var(--text-muted)',
                boxShadow: e.online ? '0 4px 12px rgba(26, 54, 93, 0.25)' : 'none'
              }"
            >{{ e.initial }}</div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <h3 class="font-semibold text-base m-0" :style="{ color: 'var(--text)' }">{{ e.name }}</h3>
                <span
                  class="text-xs px-2 py-0.5 rounded-full"
                  :style="e.online
                    ? { backgroundColor: 'rgba(47, 133, 90, 0.12)', color: '#2f855a' }
                    : { backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-muted)' }"
                >{{ e.online ? '● 在岗' : '即将上线' }}</span>
              </div>
              <p class="text-xs m-0 mt-0.5 tracking-wide" :style="{ color: 'var(--accent)' }">{{ e.role }}</p>
            </div>
            <!-- 跳转指示 -->
            <svg v-if="e.online" class="w-4 h-4 shrink-0 mt-1" fill="none" stroke="var(--text-muted)" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" /></svg>
          </div>

          <p class="text-sm leading-relaxed mb-3" :style="{ color: 'var(--text-secondary)' }">{{ e.desc }}</p>

          <!-- 编排流程图（LangGraph 节点链） -->
          <div class="emp-flow mb-3" :style="{ opacity: e.online ? 1 : 0.45 }">
            <template v-for="(node, i) in e.flow" :key="node">
              <span
                class="emp-node"
                :style="e.online && i === 0
                  ? { borderColor: 'var(--primary-light)', color: 'var(--text)' }
                  : {}"
              >{{ node }}</span>
              <svg v-if="i < e.flow.length" class="emp-arrow" fill="none" stroke="var(--text-muted)" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7-7 7M10 5l7 7-7 7" opacity="0.55" /></svg>
              <span v-if="e.loop && i === e.flow.length - 1" class="emp-loop" title="自检不达标回环重试">↺</span>
            </template>
          </div>

          <!-- 技术栈标签 -->
          <div class="flex flex-wrap gap-1.5 mb-3">
            <span
              v-for="t in e.stack"
              :key="t"
              class="text-xs px-2 py-0.5 rounded-md font-medium"
              :style="t.includes('LangGraph')
                ? { backgroundColor: 'rgba(44, 82, 130, 0.12)', color: 'var(--primary-light)' }
                : { backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-secondary)' }"
            >{{ t }}</span>
          </div>

          <!-- 底部动作 -->
          <div class="mt-auto pt-1 flex items-center justify-between">
            <span class="text-xs" :style="{ color: 'var(--text-muted)' }">{{ e.online ? '点击卡片进入专属工作台' : '编制中 · 敬请期待' }}</span>
            <span
              v-if="e.online"
              class="text-xs font-semibold"
              :style="{ color: 'var(--nav-active)' }"
            >{{ auth.isLoggedIn ? '进入工作台 →' : '登录后进入 →' }}</span>
          </div>
        </component>
      </div>

      <!-- 与通用任务的区隔说明 -->
      <div
        class="mt-6 rounded-xl border px-5 py-4 text-sm flex items-start gap-3"
        :style="{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--border)', color: 'var(--text-secondary)' }"
      >
        <svg class="w-4 h-4 shrink-0 mt-0.5" fill="none" stroke="var(--accent)" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
        <p class="m-0 leading-relaxed">
          名册员工是<b>代码编排的固定流程</b>，点击即进入专属工作台；自由装配模型与 MCP 的通用任务请在
          <router-link to="/" class="font-semibold no-underline" :style="{ color: 'var(--nav-active)' }">主页对话区</router-link>
          发起。
        </p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.emp-card {
  transition: transform 0.12s, box-shadow 0.12s;
}

.emp-card-link {
  text-decoration: none;
  cursor: pointer;
}

.emp-card-link:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}

/* 编排流程节点链 */
.emp-flow {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.emp-node {
  font-size: 11.5px;
  padding: 3px 9px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg-secondary);
  color: var(--text-secondary);
  white-space: nowrap;
}

.emp-arrow {
  width: 12px;
  height: 12px;
  flex-shrink: 0;
}

.emp-loop {
  font-size: 14px;
  color: var(--accent);
  margin-left: -2px;
}
</style>
