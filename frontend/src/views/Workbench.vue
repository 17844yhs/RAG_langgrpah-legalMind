<script setup>
import { ref, computed, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import ThemeToggle from '../components/ThemeToggle.vue'
import TaskComposer from '../components/TaskComposer.vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

// 嵌套子视图（graphclaw / agents）渲染在内容区；'/' 才是聊天面板
const showChat = computed(() => route.path === '/')

// ═══════════════════════════════════════════════════════════════
// 主页 = Agent 模式对话面板：每个对话即一个"任务"，可自选模型与 MCP；
// 固定编排的领域员工（法律助手等）收入左侧「员工名册」。
// 对话为前端预览（mock 工作流卡片），完整回答引导进入对应员工页。
// 输入卡（模型/MCP/技能弹层工具条）抽为 TaskComposer 组件：空态居中、
// 对话态沉底两处复用。
// ═══════════════════════════════════════════════════════════════

// ── 员工 ──
// 主页对话区 = 通用任务（自选模型/MCP）；代码编排的固定员工（法律助手等）
// 走左侧「员工名册」点击跳转专属工作台，不在主页开聊天框
const agents = [
  { id: 'graphclaw', name: 'GraphClaw', initial: '爪', desc: '通用编排 · 定时任务 · 技能装配', to: '/graphclaw' },
]
const currentAgent = ref(agents[0])   // 供"下一个任务"使用的员工
const agentMenuOpen = ref(false)

// 无任务时的配置草稿：创建任务时带入（选项列表在 TaskComposer 组件内）
const draftConfig = ref({ model: 'DeepSeek-V3', mcps: ['legal-mcp'] })

// 任务锁定后回显任务的配置，未开任务时跟随草稿
const activeModel = computed(() => (currentTask.value || draftConfig.value).model)
const activeMcps = computed(() => (currentTask.value || draftConfig.value).mcps)

function setModel(m) {
  draftConfig.value.model = m
}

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
  rollHint()                          // 新对话换一条 placeholder 引导
  if (!showChat.value) router.push('/')   // 从子视图回聊天面板
}

function openTask(t) {
  if (streaming.value) return
  currentTaskId.value = t.id
  if (!showChat.value) router.push('/')   // 子视图中点任务回聊天面板
}

// ── 对话发送 + mock 工作流 ──
const chatScroll = ref(null)

// Trae Agent 式空态引导：建议走输入框 placeholder 轮换，不占版面
const hintPool = [
  '检索最新法规动态并生成要点摘要…',
  '整理一份竞品分析框架…',
  '每天 9 点推送行业新闻汇总…',
  '把会议记录整理成行动清单…',
  '写一封项目延期通知邮件…',
]
const composerHint = ref(hintPool[0])
function rollHint() {
  composerHint.value = hintPool[Math.floor(Math.random() * hintPool.length)]
}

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

// text 由 TaskComposer emit（输入框）或建议卡片直接传入
function send(text) {
  const content = (text || '').trim()
  if (!content || streaming.value) return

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
// 定时任务/技能连接器同指 /graphclaw，用 tab query 区分入口与高亮
const sideNav = [
  { label: '定时任务', icon: 'clock', to: '/graphclaw?tab=tasks' },
  { label: '技能连接器', icon: 'grid', to: '/graphclaw?tab=skills', note: 'BETA' },
]

// 侧栏高亮：path + query 精确匹配（两个 GraphClaw 入口互斥点亮）
function isNavActive(item) {
  const [path, qs] = item.to.split('?')
  if (route.path !== path) return false
  if (!qs) return !route.query.tab
  const want = new URLSearchParams(qs)
  return [...want.keys()].every(k => route.query[k] === want.get(k))
}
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
          <span class="wb-task-agent" :style="{ background: t.agentId === 'graphclaw' ? 'linear-gradient(135deg, #52525b, var(--accent))' : 'linear-gradient(135deg, var(--primary), var(--primary-light))' }">{{ agents.find(a => a.id === t.agentId).initial }}</span>
          <span class="wb-task-title">{{ t.title }}</span>
        </button>
        <p v-if="!tasks.length" class="wb-zone-empty">发送消息即创建任务</p>
      </div>

      <!-- 编排员工入口 -->
      <nav class="wb-nav">
        <router-link to="/agents" class="wb-nav-item wb-nav-feature" :class="{ 'wb-nav-on': isNavActive({ to: '/agents' }) }">
          <svg class="wb-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a4 4 0 00-3-3.87M9 20H4v-2a4 4 0 013-3.87m6-1.13a4 4 0 10-4-4 4 4 0 004 4zm6-4a3 3 0 11-3-3" /></svg>
          <span>员工名册</span>
          <em class="wb-nav-note">编排 Agent</em>
        </router-link>
        <router-link v-for="item in sideNav" :key="item.label" :to="item.to" class="wb-nav-item" :class="{ 'wb-nav-on': isNavActive(item) }">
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
      <!-- 嵌套子视图（GraphClaw / 员工名册）：侧栏常驻，仅内容区切换 -->
      <router-view v-if="!showChat" class="ag-subview" />

      <template v-else>
      <!-- 顶部：任务打开时显示任务 tab（配置已锁定），否则显示员工选择器 -->
      <div class="ag-topbar">
        <div v-if="currentTask" class="ag-tab">
          <span class="ag-tab-dot"></span>
          <span class="ag-tab-title">{{ currentTask.title }}</span>
          <span class="ag-tab-meta">{{ currentTask.model }}</span>
          <button @click="newChat" class="ag-tab-close" title="结束此任务，开新对话">✕</button>
        </div>
        <div v-else class="ag-agent-picker" @click="agentMenuOpen = !agentMenuOpen">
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
              <span class="ag-opt-badge" :style="{ background: a.id === 'legal' ? 'linear-gradient(135deg, var(--primary), var(--primary-light))' : 'linear-gradient(135deg, #52525b, var(--accent))' }">{{ a.initial }}</span>
              <span class="ag-opt-body">
                <b>{{ a.name }}</b>
                <small>{{ a.desc }}</small>
              </span>
              <svg v-if="a.id === displayAgent.id" class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" /></svg>
            </button>
          </div>
        </div>
        <button @click="newChat" class="ag-newchat">＋ 新对话</button>
      </div>

      <!-- 空态：Trae 官网 "Build With TRAE" 式——居中粗黑标题 + 大输入卡 -->
      <div v-if="!messages.length" class="ag-empty">
        <div class="ag-empty-inner">
          <h1 class="ag-hero">Build With Hermsgx</h1>
          <TaskComposer
            class="ag-empty-composer"
            :agent-name="displayAgent.name"
            :placeholder="composerHint"
            :model="activeModel"
            :mcps="activeMcps"
            :locked="!!currentTask"
            :streaming="streaming"
            @send="send"
            @pick-model="setModel"
            @toggle-tool="toggleMcp"
          />
          <p class="ag-roster-hint">
            需要法律咨询等专业服务？
            <router-link to="/agents" class="ag-roster-link">员工名册 →</router-link>
          </p>
          <p class="ag-disclaimer">主页对话为能力预览 · 完整回答在各员工工作台生成</p>
        </div>
      </div>

      <!-- 对话态：消息流滚动 + 输入卡沉底 -->
      <template v-else>
        <div ref="chatScroll" class="ag-scroll">
          <div class="ag-thread">
            <div v-for="(m, idx) in messages" :key="idx" class="ag-msg" :class="m.role === 'user' ? 'ag-msg-user' : 'ag-msg-agent'">
              <div v-if="m.role === 'user'" class="ag-bubble-user">{{ m.text }}</div>

              <template v-else>
                <div class="ag-agent-row">
                  <span class="ag-avatar" :style="{ background: currentTask.agentId === 'graphclaw' ? 'linear-gradient(135deg, #52525b, var(--accent))' : 'linear-gradient(135deg, var(--primary), var(--primary-light))' }">{{ displayAgent.initial }}</span>
                  <span class="ag-agent-name">{{ displayAgent.name }}</span>
                  <!-- 任务配置回显（Trae 式：卡片头部元信息） -->
                  <span class="ag-task-meta">{{ currentTask.model }} · {{ currentTask.mcps.length }} 项装配</span>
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

        <div class="ag-input-zone">
          <TaskComposer
            :agent-name="displayAgent.name"
            :model="activeModel"
            :mcps="activeMcps"
            :locked="!!currentTask"
            :streaming="streaming"
            @send="send"
            @pick-model="setModel"
            @toggle-tool="toggleMcp"
          />
        </div>
      </template>
      </template>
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
  background: rgba(37, 99, 235, 0.14);
  border: 1px solid rgba(37, 99, 235, 0.3);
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

/* 当前子视图高亮：金色文字 + 淡金底（呼应全局导航语言；由 isNavActive 精确控制） */
.wb-nav-on {
  color: var(--nav-active);
  background: rgba(37, 99, 235, 0.10);
  font-weight: 600;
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
  background: rgba(37, 99, 235, 0.14);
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

/* 嵌套子视图（GraphClaw / 员工名册）：占满内容区独立滚动 */
.ag-subview {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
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

/* 任务 tab：对话进行中替代员工选择器（配置已锁定） */
.ag-tab {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  max-width: 420px;
  padding: 5px 8px 5px 12px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: var(--bg-secondary);
  user-select: none;
}

.ag-tab-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--accent);
  flex-shrink: 0;
}

.ag-tab-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ag-tab-meta {
  font-size: 11px;
  color: var(--text-muted);
  flex-shrink: 0;
}

.ag-tab-close {
  width: 20px;
  height: 20px;
  border: none;
  border-radius: 6px;
  background: none;
  color: var(--text-muted);
  font-size: 11px;
  cursor: pointer;
  flex-shrink: 0;
  line-height: 1;
}

.ag-tab-close:hover {
  background: var(--bg-tertiary);
  color: var(--text);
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

/* ── 空态：Trae Agent 式——垂直居中仅一个输入卡 ── */
.ag-empty {
  flex: 1;
  display: flex;
  align-items: center;
  overflow-y: auto;
  padding: 24px;
}

.ag-empty-inner {
  width: 100%;
  max-width: 640px;
  margin: 0 auto;
  text-align: center;
}

/* Trae 官网式标题：粗黑 sans，无 serif、无渐变 */
.ag-hero {
  font-size: 1.9rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--text);
  margin: 0 0 22px;
}

.ag-empty-composer {
  text-align: left;
}

.ag-roster-hint {
  margin: 20px 0 0;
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
  background: rgba(37, 99, 235, 0.18);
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

/* 输入区（对话态沉底；输入卡样式在 TaskComposer 组件内） */
.ag-input-zone {
  padding: 10px 24px 14px;
}

.ag-disclaimer {
  font-size: 11.5px;
  color: var(--text-muted);
  margin: 10px 0 0;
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
