<script setup>
import { ref, computed, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import ThemeToggle from '../components/ThemeToggle.vue'

const auth = useAuthStore()
const router = useRouter()

// ═══════════════════════════════════════════════════════════════
// 主页 = Agent 模式对话面板：每个对话即一个"任务"，可自选模型与 MCP；
// 固定编排的领域员工（法律助手等）收入左侧「员工名册」。
// 对话为前端预览（mock 工作流卡片），完整回答引导进入对应员工页。
// ═══════════════════════════════════════════════════════════════

// ── 员工与配置选项 ──
// 主页对话区 = 通用任务（自选模型/MCP）；代码编排的固定员工（法律助手等）
// 走左侧「员工名册」点击跳转专属工作台，不在主页开聊天框
const agents = [
  { id: 'graphclaw', name: 'GraphClaw', initial: '爪', desc: '通用编排 · 定时任务 · 技能装配', to: '/graphclaw' },
]
const currentAgent = ref(agents[0])   // 供"下一个任务"使用的员工
const agentMenuOpen = ref(false)

const models = ['DeepSeek-V3', 'GPT-4o', 'Claude-Sonnet', 'Qwen-Max']   // TODO-BE: 从配置中心拉取
const mcpOptions = [
  { id: 'legal-mcp', label: '法律检索 MCP' },
  { id: 'web', label: '网页搜索' },
  { id: 'doc', label: '文档生成 Skill' },
  { id: 'mail', label: '邮件通知' },
]
// 无任务时的配置草稿：创建任务时带入
const draftConfig = ref({ model: models[0], mcps: ['legal-mcp'] })

function toggleMcp(id) {
  const cfg = currentTask.value || draftConfig.value
  const i = cfg.mcps.indexOf(id)
  if (i >= 0) cfg.mcps.splice(i, 1)
  else cfg.mcps.push(id)
}

// ── 任务（每个对话 = 一个任务）──
const tasks = ref([])                 // TODO-BE: 持久化到后端会话表
const currentTaskId = ref(null)
const currentTask = computed(() => tasks.value.find(t => t.id === currentTaskId.value) || null)
const messages = computed(() => (currentTask.value ? currentTask.value.messages : []))
const streaming = ref(false)

// 顶部选择器展示：任务中显示该任务的员工，否则显示待用员工
const displayAgent = computed(() =>
  currentTask.value ? agents.find(a => a.id === currentTask.value.agentId) : currentAgent.value
)

function pickAgent(a) {
  currentAgent.value = a
  agentMenuOpen.value = false
}

function newChat() {
  if (streaming.value) return
  currentTaskId.value = null          // 回到"未开始"态，发送后自动建新任务
}

function openTask(t) {
  if (streaming.value) return
  currentTaskId.value = t.id
}

// ── 对话发送 + mock 工作流 ──
const draft = ref('')
const chatScroll = ref(null)

const suggestions = ['检索最新法规动态并生成要点摘要', '整理一份竞品分析框架', '每天 9 点推送行业新闻汇总', '把会议记录整理成行动清单']

async function scrollBottom() {
  await nextTick()
  if (chatScroll.value) chatScroll.value.scrollTop = chatScroll.value.scrollHeight
}

// 按任务的员工与配置动态生成步骤（映射后端 LangGraph stage 打点）
function workflowSteps(task) {
  if (task.agentId === 'legal') {
    const retrieval = task.mcps.includes('legal-mcp')
      ? '法律检索 MCP · 4310 法条 + 44 案例'
      : task.mcps.includes('web')
        ? '网页搜索 · 实时资讯'
        : '内部知识 · 参数化回答'
    return [
      { label: '意图识别 · 法律咨询', status: 'pending' },
      { label: retrieval, status: 'pending' },
      { label: `生成回答 · ${task.model}`, status: 'pending' },
      { label: '质量门控 · 自检 faithfulness', status: 'pending' },
    ]
  }
  const picked = mcpOptions.filter(m => task.mcps.includes(m.id)).map(m => m.label).join('、') || '无外部技能'
  return [
    { label: `装配技能 · ${picked}`, status: 'pending' },
    { label: `编排执行 · ${task.model}`, status: 'pending' },
    { label: '结果汇总', status: 'pending' },
  ]
}

function send(text) {
  const content = (text ?? draft.value).trim()
  if (!content || streaming.value) return
  draft.value = ''

  // 无当前任务 → 以首条消息为题创建任务，带入员工与配置
  let task = currentTask.value
  if (!task) {
    task = {
      id: `t${Date.now()}`,
      title: content.length > 16 ? content.slice(0, 16) + '…' : content,
      agentId: currentAgent.value.id,
      model: draftConfig.value.model,
      mcps: [...draftConfig.value.mcps],
      messages: [],
    }
    tasks.value.unshift(task)
    currentTaskId.value = task.id
  }

  task.messages.push({ role: 'user', text: content })
  const msg = { role: 'agent', steps: workflowSteps(task), text: '' }
  task.messages.push(msg)
  streaming.value = true
  scrollBottom()

  const steps = msg.steps
  let i = 0
  function runStep() {
    if (i > 0) steps[i - 1].status = 'done'
    if (i < steps.length) {
      steps[i].status = 'running'
      i++
      scrollBottom()
      setTimeout(runStep, 480)
    } else {
      const agent = agents.find(a => a.id === task.agentId)
      msg.text =
        task.agentId === 'legal'
          ? '已按所选模型与技能完成预览流程。进入法律员工工作台即可查看基于知识库的完整回答。'
          : '技能装配完成。进入 GraphClaw 工作台即可编排执行完整任务。'
      msg.cta = agent
      streaming.value = false
      scrollBottom()
    }
  }
  setTimeout(runStep, 380)
}

// ── 侧栏导航 ──
const sideNav = [
  { label: '定时任务', icon: 'clock', to: '/graphclaw' },
  { label: '技能连接器', icon: 'grid', to: '/graphclaw', note: 'BETA' },
]
</script>

<template>
  <div class="wb-layout">
    <!-- ==================== 左侧边栏 ==================== -->
    <aside class="wb-sidebar">
      <router-link to="/" class="wb-brand">
        <span class="wb-brand-badge">H</span>
        <span class="wb-brand-name">Hermsgx</span>
        <span class="wb-brand-ver">BETA</span>
      </router-link>

      <!-- 新建对话 -->
      <button @click="newChat" class="wb-nav-item wb-nav-btn wb-newchat">
        <svg class="wb-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-width="2" d="M12 5v14M5 12h14" /></svg>
        <span>新建对话</span>
      </button>

      <!-- 任务列表（每个对话一个任务） -->
      <div class="wb-task-zone">
        <p class="wb-zone-title">任务</p>
        <button
          v-for="t in tasks"
          :key="t.id"
          @click="openTask(t)"
          class="wb-task-item"
          :class="{ 'wb-task-on': t.id === currentTaskId }"
        >
          <span class="wb-task-agent" :style="{ background: t.agentId === 'graphclaw' ? 'linear-gradient(135deg, #9a7b2f, var(--accent))' : 'linear-gradient(135deg, var(--primary), var(--primary-light))' }">{{ agents.find(a => a.id === t.agentId).initial }}</span>
          <span class="wb-task-title">{{ t.title }}</span>
        </button>
        <p v-if="!tasks.length" class="wb-zone-empty">发送消息即创建任务</p>
      </div>

      <!-- 编排员工入口 -->
      <nav class="wb-nav">
        <router-link to="/agents" class="wb-nav-item wb-nav-feature">
          <svg class="wb-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a4 4 0 00-3-3.87M9 20H4v-2a4 4 0 013-3.87m6-1.13a4 4 0 10-4-4 4 4 0 004 4zm6-4a3 3 0 11-3-3" /></svg>
          <span>员工名册</span>
          <em class="wb-nav-note">编排 Agent</em>
        </router-link>
        <router-link v-for="item in sideNav" :key="item.label" :to="item.to" class="wb-nav-item">
          <svg v-if="item.icon === 'clock'" class="wb-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
          <svg v-else class="wb-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 112-2h12a2 2 0 112 2v12a2 2 0 11-2 2H6a2 2 0 11-2-2V6z" /></svg>
          <span>{{ item.label }}</span>
          <em v-if="item.note" class="wb-nav-note">{{ item.note }}</em>
        </router-link>
      </nav>

      <div class="flex-1"></div>

      <div class="wb-user">
        <template v-if="auth.isLoggedIn">
          <span class="wb-user-avatar">{{ (auth.nickname || auth.username || 'U').slice(0, 1) }}</span>
          <span class="wb-user-name">{{ auth.nickname || auth.username }}</span>
          <ThemeToggle />
          <button @click="auth.logout(); router.push('/')" class="wb-user-act" title="退出登录">退出</button>
        </template>
        <template v-else>
          <span class="wb-user-avatar" :style="{ background: 'var(--bg-tertiary)', color: 'var(--text-muted)' }">?</span>
          <span class="wb-user-name">未登录</span>
          <ThemeToggle />
          <router-link to="/login" class="wb-user-act no-underline">登录</router-link>
        </template>
      </div>
    </aside>

    <!-- ==================== 右侧：Agent 任务面板 ==================== -->
    <main class="ag-main">
      <!-- 顶部：员工选择器 -->
      <div class="ag-topbar">
        <div class="ag-agent-picker" @click="agentMenuOpen = !agentMenuOpen">
          <span class="ag-agent-dot" :style="{ backgroundColor: displayAgent.id === 'legal' ? 'var(--primary-light)' : 'var(--accent)' }"></span>
          <b>{{ displayAgent.name }}</b>
          <span class="ag-caret">▾</span>
          <div v-if="agentMenuOpen" class="ag-agent-menu">
            <button
              v-for="a in agents"
              :key="a.id"
              @click.stop="pickAgent(a)"
              class="ag-agent-opt"
              :class="{ 'ag-agent-opt-on': a.id === displayAgent.id }"
            >
              <span class="ag-opt-badge" :style="{ background: a.id === 'legal' ? 'linear-gradient(135deg, var(--primary), var(--primary-light))' : 'linear-gradient(135deg, #9a7b2f, var(--accent))' }">{{ a.initial }}</span>
              <span class="ag-opt-body">
                <b>{{ a.name }}</b>
                <small>{{ a.desc }}</small>
              </span>
              <svg v-if="a.id === displayAgent.id" class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" /></svg>
            </button>
          </div>
        </div>
        <button v-if="currentTask" @click="newChat" class="ag-newchat">＋ 新对话</button>
      </div>

      <!-- 对话流 -->
      <div ref="chatScroll" class="ag-scroll">
        <div v-if="!messages.length" class="ag-welcome">
          <div class="ag-welcome-badge">{{ currentAgent.initial }}</div>
          <h1 class="ag-title">Hermsgx，我帮你</h1>
          <p class="ag-sub">每个对话都是一个任务：自选模型与 MCP，员工会展示自己的工作过程。</p>
          <div class="ag-suggest">
            <button v-for="s in suggestions" :key="s" @click="send(s)" class="ag-suggest-chip">{{ s }}</button>
          </div>
          <p class="ag-roster-hint">
            需要法律咨询等专业服务？
            <router-link to="/agents" class="ag-roster-link">在员工名册选择固定编排员工 →</router-link>
          </p>
        </div>

        <div v-else class="ag-thread">
          <div v-for="(m, idx) in messages" :key="idx" class="ag-msg" :class="m.role === 'user' ? 'ag-msg-user' : 'ag-msg-agent'">
            <div v-if="m.role === 'user'" class="ag-bubble-user">{{ m.text }}</div>

            <template v-else>
              <div class="ag-agent-row">
                <span class="ag-avatar" :style="{ background: currentTask.agentId === 'graphclaw' ? 'linear-gradient(135deg, #9a7b2f, var(--accent))' : 'linear-gradient(135deg, var(--primary), var(--primary-light))' }">{{ displayAgent.initial }}</span>
                <span class="ag-agent-name">{{ displayAgent.name }}</span>
                <!-- 任务配置回显（Trae 式：卡片头部元信息） -->
                <span class="ag-task-meta">{{ currentTask.model }} · {{ currentTask.mcps.length }} 项 MCP</span>
              </div>

              <div class="ag-steps-card">
                <div v-for="st in m.steps" :key="st.label" class="ag-step">
                  <span class="ag-step-icon" :class="'st-' + st.status">
                    <svg v-if="st.status === 'done'" class="w-3 h-3" fill="none" stroke="currentColor" stroke-width="3" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" /></svg>
                    <span v-else-if="st.status === 'running'" class="ag-spin"></span>
                    <span v-else class="ag-step-dot"></span>
                  </span>
                  <span class="ag-step-label" :class="{ 'ag-step-on': st.status === 'running', 'ag-step-done': st.status === 'done' }">{{ st.label }}</span>
                </div>
              </div>

              <div v-if="m.text" class="ag-answer">
                {{ m.text }}
                <router-link v-if="m.cta" :to="m.cta.to" class="ag-cta">进入{{ m.cta.name }}工作台 →</router-link>
              </div>
            </template>
          </div>
        </div>
      </div>

      <!-- 底部输入区：配置条 + 输入框 -->
      <div class="ag-input-zone">
        <div class="ag-input-card">
          <!-- 任务配置条：模型 + MCP（新任务的默认配置） -->
          <div class="ag-config-row">
            <span class="ag-config-tag">模型</span>
            <select v-model="draftConfig.model" class="ag-model-select" :disabled="!!currentTask" :title="currentTask ? '任务创建后模型锁定' : '选择大模型'">
              <option v-for="m in models" :key="m" :value="m">{{ m }}</option>
            </select>
            <span class="ag-config-tag">MCP</span>
            <button
              v-for="opt in mcpOptions"
              :key="opt.id"
              @click="toggleMcp(opt.id)"
              class="ag-mcp-chip"
              :class="{ 'ag-mcp-on': (currentTask || draftConfig).mcps.includes(opt.id) }"
              :disabled="!!currentTask"
              :title="currentTask ? '任务创建后 MCP 锁定' : '装配到本任务'"
            >{{ opt.label }}</button>
          </div>

          <textarea
            v-model="draft"
            rows="2"
            class="ag-input"
            :placeholder="`给 ${displayAgent.name} 下达任务…`"
            @keydown.enter.exact.prevent="send()"
          ></textarea>
          <div class="ag-input-bar">
            <button class="ag-at" @click="agentMenuOpen = true" title="切换数字员工">@</button>
            <span class="ag-slash">任务创建后配置锁定 · 新对话可重新选择</span>
            <button @click="send()" :disabled="streaming" class="ag-send" :style="streaming ? { opacity: 0.5, cursor: 'wait' } : {}">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 14l-7 7m0 0l-7-7m7 7V3" /></svg>
            </button>
          </div>
        </div>
        <p class="ag-disclaimer">主页对话为能力预览 · 完整回答在各员工工作台生成</p>
      </div>
    </main>
  </div>
</template>

<style scoped>
.wb-layout {
  display: flex;
  height: 100vh;
  min-height: 480px;
}

/* ── 侧栏 ── */
.wb-sidebar {
  width: 232px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg-secondary);
  border-right: 1px solid var(--border);
  padding: 14px 10px;
  overflow-y: auto;
}

.wb-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  margin-bottom: 14px;
  text-decoration: none;
}

.wb-brand-badge {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 700;
  font-size: 15px;
  background: linear-gradient(135deg, var(--primary-light), var(--primary-dark));
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.22);
}

.wb-brand-name {
  font-family: 'Noto Serif SC', Georgia, serif;
  font-weight: 700;
  font-size: 16px;
  color: var(--text);
}

.wb-brand-ver {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 999px;
  color: var(--nav-active);
  background: rgba(201, 168, 76, 0.14);
  border: 1px solid rgba(201, 168, 76, 0.3);
}

.wb-newchat {
  margin-bottom: 6px;
  color: var(--text);
  font-weight: 600;
}

.wb-nav-btn {
  border: none;
  background: none;
  width: 100%;
  cursor: pointer;
  font-family: inherit;
  text-align: left;
}

.wb-nav-btn:hover {
  background: var(--bg-tertiary);
}

.wb-task-zone {
  flex-shrink: 0;
  max-height: 260px;
  overflow-y: auto;
  margin-bottom: 10px;
}

.wb-zone-title {
  margin: 4px 8px 4px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
}

.wb-task-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 7px 10px;
  border: none;
  border-radius: 8px;
  background: none;
  cursor: pointer;
  font-family: inherit;
  text-align: left;
}

.wb-task-item:hover {
  background: var(--bg-tertiary);
}

.wb-task-on {
  background: var(--bg);
  box-shadow: var(--shadow-sm);
}

.wb-task-agent {
  width: 20px;
  height: 20px;
  border-radius: 6px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
}

.wb-task-title {
  flex: 1;
  min-width: 0;
  font-size: 12.5px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.wb-task-on .wb-task-title {
  color: var(--text);
  font-weight: 500;
}

.wb-zone-empty {
  margin: 2px 8px;
  font-size: 11.5px;
  color: var(--text-muted);
}

.wb-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.wb-nav-item {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 10px;
  border-radius: 8px;
  font-size: 13.5px;
  color: var(--text-secondary);
  text-decoration: none;
  transition: background-color 0.12s, color 0.12s;
}

.wb-nav-item:hover {
  background: var(--bg-tertiary);
  color: var(--text);
}

.wb-nav-feature {
  color: var(--text);
  font-weight: 600;
  border: 1px dashed var(--accent);
  margin-bottom: 4px;
}

.wb-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.wb-nav-note {
  margin-left: auto;
  font-style: normal;
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 999px;
  color: var(--nav-active);
  background: rgba(201, 168, 76, 0.14);
}

.flex-1 {
  flex: 1;
}

.wb-user {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 8px;
  border-top: 1px solid var(--border);
}

.wb-user-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  color: #fff;
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  flex-shrink: 0;
}

.wb-user-name {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.wb-user-act {
  font-size: 12px;
  color: var(--text-muted);
  background: none;
  border: none;
  cursor: pointer;
  padding: 2px 4px;
}

.wb-user-act:hover {
  color: var(--text);
}

/* ── Agent 任务面板 ── */
.ag-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg);
}

.ag-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  border-bottom: 1px solid var(--border);
}

.ag-agent-picker {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 12px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  user-select: none;
}

.ag-agent-picker:hover {
  border-color: var(--primary-light);
}

.ag-agent-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.ag-caret {
  font-size: 10px;
  color: var(--text-muted);
}

.ag-agent-menu {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  width: 280px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow-lg);
  padding: 6px;
  z-index: 60;
}

.ag-agent-opt {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 9px 10px;
  border: none;
  border-radius: 9px;
  background: none;
  cursor: pointer;
  text-align: left;
  font-family: inherit;
}

.ag-agent-opt:hover {
  background: var(--bg-tertiary);
}

.ag-agent-opt-on {
  background: var(--bg-secondary);
}

.ag-opt-badge {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 13px;
  font-weight: 700;
}

.ag-opt-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 1px;
  color: var(--text);
}

.ag-opt-body small {
  color: var(--text-muted);
  font-size: 11px;
}

.ag-newchat {
  border: none;
  background: none;
  color: var(--text-secondary);
  font-size: 12.5px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 7px;
  font-family: inherit;
}

.ag-newchat:hover {
  background: var(--bg-tertiary);
  color: var(--text);
}

.ag-scroll {
  flex: 1;
  overflow-y: auto;
}

.ag-welcome {
  max-width: 640px;
  margin: 0 auto;
  padding: 64px 24px 24px;
  text-align: center;
}

.ag-welcome-badge {
  width: 52px;
  height: 52px;
  margin: 0 auto 16px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 22px;
  font-weight: 700;
  font-family: 'Noto Serif SC', Georgia, serif;
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  box-shadow: 0 6px 18px rgba(26, 54, 93, 0.3);
}

.ag-title {
  font-family: 'Noto Serif SC', Georgia, serif;
  font-size: 2.1rem;
  font-weight: 700;
  margin: 0 0 10px;
  color: var(--text);
}

.ag-sub {
  font-size: 14px;
  color: var(--text-secondary);
  margin: 0 0 22px;
}

.ag-suggest {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}

.ag-suggest-chip {
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.12s;
}

.ag-suggest-chip:hover {
  border-color: var(--primary-light);
  color: var(--text);
  background: var(--bg-secondary);
}

.ag-roster-hint {
  margin: 14px 0 0;
  font-size: 12.5px;
  color: var(--text-muted);
}

.ag-roster-link {
  color: var(--nav-active);
  font-weight: 600;
  text-decoration: none;
}

.ag-roster-link:hover {
  text-decoration: underline;
}

.ag-thread {
  max-width: 680px;
  margin: 0 auto;
  padding: 24px 24px 12px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.ag-msg-user {
  display: flex;
  justify-content: flex-end;
}

.ag-bubble-user {
  max-width: 78%;
  padding: 10px 14px;
  border-radius: 14px 14px 4px 14px;
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  color: #fff;
  font-size: 14px;
  line-height: 1.6;
  box-shadow: var(--shadow-sm);
}

.ag-agent-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.ag-avatar {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 12px;
  font-weight: 700;
}

.ag-agent-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
}

.ag-task-meta {
  font-size: 11.5px;
  color: var(--text-muted);
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--bg-tertiary);
}

.ag-steps-card {
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--bg-secondary);
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-width: 440px;
}

.ag-step {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 13px;
}

.ag-step-icon {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.st-done {
  background: rgba(47, 133, 90, 0.15);
  color: #2f855a;
}

.st-running {
  background: rgba(201, 168, 76, 0.18);
}

.ag-step-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--text-muted);
}

.ag-spin {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: 2px solid var(--accent);
  border-top-color: transparent;
  animation: ag-rotate 0.7s linear infinite;
}

@keyframes ag-rotate {
  to { transform: rotate(360deg); }
}

.ag-step-label {
  color: var(--text-muted);
}

.ag-step-on {
  color: var(--nav-active);
  font-weight: 500;
}

.ag-step-done {
  color: var(--text-secondary);
}

.ag-answer {
  font-size: 14px;
  line-height: 1.7;
  color: var(--text);
  max-width: 560px;
}

.ag-cta {
  display: inline-flex;
  margin-left: 8px;
  color: var(--nav-active);
  font-weight: 600;
  text-decoration: none;
}

.ag-cta:hover {
  text-decoration: underline;
}

/* 输入区 */
.ag-input-zone {
  padding: 10px 24px 14px;
}

.ag-input-card {
  max-width: 680px;
  margin: 0 auto;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: var(--shadow-lg);
  padding: 10px 14px 8px;
  transition: border-color 0.15s;
}

.ag-input-card:focus-within {
  border-color: var(--primary-light);
}

.ag-config-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding-bottom: 8px;
  margin-bottom: 8px;
  border-bottom: 1px dashed var(--border);
}

.ag-config-tag {
  font-size: 11px;
  color: var(--text-muted);
  font-weight: 600;
}

.ag-model-select {
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--bg-secondary);
  color: var(--text);
  font-size: 12px;
  padding: 3px 6px;
  font-family: inherit;
  cursor: pointer;
  outline: none;
}

.ag-model-select:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.ag-mcp-chip {
  padding: 3px 10px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text-muted);
  font-size: 11.5px;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.12s;
}

.ag-mcp-chip:hover:not(:disabled) {
  border-color: var(--primary-light);
  color: var(--text);
}

.ag-mcp-on {
  background: rgba(201, 168, 76, 0.15);
  border-color: var(--accent);
  color: var(--nav-active);
  font-weight: 500;
}

.ag-mcp-chip:disabled {
  cursor: not-allowed;
}

.ag-input {
  width: 100%;
  border: none;
  outline: none;
  resize: none;
  background: transparent;
  font-size: 14px;
  line-height: 1.6;
  color: var(--text);
  font-family: inherit;
}

.ag-input::placeholder {
  color: var(--text-muted);
}

.ag-input-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 4px;
}

.ag-at {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  border: none;
  background: var(--bg-tertiary);
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.ag-at:hover {
  color: var(--text);
}

.ag-slash {
  flex: 1;
  font-size: 11.5px;
  color: var(--text-muted);
}

.ag-send {
  width: 32px;
  height: 32px;
  border-radius: 10px;
  border: none;
  cursor: pointer;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--primary), var(--primary-light));
  box-shadow: 0 2px 8px rgba(26, 54, 93, 0.3);
  transition: transform 0.1s;
}

.ag-send:hover:not(:disabled) {
  transform: translateY(1px);
}

.ag-disclaimer {
  text-align: center;
  font-size: 11.5px;
  color: var(--text-muted);
  margin: 8px 0 0;
}

@media (max-width: 768px) {
  .wb-sidebar {
    width: 190px;
  }
  .ag-title {
    font-size: 1.6rem;
  }
}
</style>
