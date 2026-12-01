<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'

// ═══════════════════════════════════════════════════════════════
// GraphClaw — 通用编排 Agent，工作台内嵌双视图（侧栏 ?tab= 驱动）：
//   ?tab=tasks  → 定时任务（默认，直接访问 /graphclaw 也是它）
//   ?tab=skills → 技能连接器（内含 Skills / MCP / 插件 三个 tab）
// 数据为前端 mock，后端接入点已标注（TODO-BE），接口就位后替换即可。
// ═══════════════════════════════════════════════════════════════

const route = useRoute()
const auth = useAuthStore()

const view = computed(() => (route.query.tab === 'skills' ? 'skills' : 'tasks'))

// ── 定时任务（TODO-BE: GET/POST/PATCH/DELETE /api/v1/graphclaw/tasks）──
// CronTask: { id, name, schedule(展示文案，后端存 cron 表达式),
//             instruction(到点执行的指令), enabled, next_run,
//             last_result: 'success'|'failed'|'pending' }
const tasks = ref([
  { id: 't1', name: '每日法规快报', schedule: '每天 09:00', instruction: '检索最新发布的法律法规并生成 3 条要点摘要', enabled: true, next_run: '明天 09:00', last_result: 'success' },
  { id: 't2', name: '周度案例追踪', schedule: '每周一 08:30', instruction: '跟踪劳动纠纷领域新增判例，汇总趋势', enabled: true, next_run: '下周一 08:30', last_result: 'pending' },
  { id: 't3', name: '文书模板巡检', schedule: '每月 1 日', instruction: '校验文书模板链接与条款引用有效性', enabled: false, next_run: '—', last_result: 'failed' },
])

const showTaskForm = ref(false)
const taskForm = ref({ name: '', schedule: '每天 09:00', instruction: '' })
const scheduleOptions = ['每天 09:00', '每周一 08:30', '每小时', '每月 1 日']

function addTask() {
  if (!taskForm.value.name || !taskForm.value.instruction) return
  // TODO-BE: POST 后由后端返回 id 与 next_run；前端 mock 直接推入
  tasks.value.unshift({
    id: `t${Date.now()}`,
    name: taskForm.value.name,
    schedule: taskForm.value.schedule,
    instruction: taskForm.value.instruction,
    enabled: true,
    next_run: '已排期',
    last_result: 'pending',
  })
  taskForm.value = { name: '', schedule: scheduleOptions[0], instruction: '' }
  showTaskForm.value = false
}

function toggleTask(t) {
  t.enabled = !t.enabled
  if (!t.enabled) t.next_run = '—'
  else t.next_run = '已排期'
  // TODO-BE: PATCH /tasks/{id}/toggle
}

function removeTask(t) {
  tasks.value = tasks.value.filter(x => x.id !== t.id)
  // TODO-BE: DELETE /tasks/{id}
}

const resultLabel = { success: '上次成功', failed: '上次失败', pending: '待执行' }

const tasksOn = computed(() => tasks.value.filter(t => t.enabled).length)

// ── 技能连接器（TODO-BE: GET/PATCH /api/v1/graphclaw/skills）──
// Connector: { id, name, type: 'MCP'|'Skill'|'Tool'|'Plugin', scope: 'local'|'remote'(MCP/Tool), desc, enabled }
const connectors = ref([
  { id: 's1', name: '文档生成 Skill', type: 'Skill', desc: '按模板产出结构化 Word/PDF 文书', enabled: false },
  { id: 'm1', name: '法律检索 MCP', type: 'MCP', scope: 'local', desc: '连接 LegalMind 知识库：4310 条法条 + 44 篇案例全文', enabled: true },
  { id: 'm4', name: '本地文件 MCP', type: 'MCP', scope: 'local', desc: '读写本地工作区文件，供 RAG 检索与文书生成取材', enabled: false },
  { id: 'm2', name: '邮件通知 MCP', type: 'MCP', scope: 'remote', desc: '任务完成后向指定邮箱推送结果摘要', enabled: false },
  { id: 'm3', name: '网页搜索', type: 'Tool', scope: 'remote', desc: '实时联网检索，获取最新资讯与政策动态', enabled: true },
  { id: 'p1', name: '代码解释器', type: 'Plugin', desc: '沙箱执行 Python，用于数据统计与文件处理', enabled: false },
  { id: 'p2', name: '图表生成', type: 'Plugin', desc: '将数据渲染为可视化图表（折线/柱状/饼图）', enabled: false },
  { id: 'p3', name: 'OCR 识别', type: 'Plugin', desc: '扫描件与图片中的文字提取，支持表格还原', enabled: false },
])

// 技能连接器内部三 tab：Skills / MCP / 插件
const skillTab = ref('skills')
const tabDefs = [
  { key: 'skills', label: 'Skills' },
  { key: 'mcp', label: 'MCP' },
  { key: 'plugins', label: '插件' },
]
const tabFilter = { skills: ['Skill'], mcp: ['MCP', 'Tool'], plugins: ['Plugin'] }

// Trae 市场式搜索：按名称/描述过滤当前 tab
const search = ref('')
function hit(c) {
  const q = search.value.trim().toLowerCase()
  return !q || (c.name + ' ' + c.desc).toLowerCase().includes(q)
}

const shownConnectors = computed(() =>
  connectors.value.filter(c => tabFilter[skillTab.value].includes(c.type) && hit(c))
)

// MCP tab 分本地/远程两组（Tool 归远程连接器）
const mcpGroups = computed(() => {
  const items = shownConnectors.value
  return [
    { key: 'local', label: '本地 MCP', hint: '本机进程直连', items: items.filter(c => c.scope === 'local') },
    { key: 'remote', label: '远程 MCP', hint: 'HTTP / SSE 服务', items: items.filter(c => c.scope === 'remote') },
  ].filter(g => g.items.length)
})

const scopeLabel = { local: '本地', remote: '远程' }

const tabMeta = computed(() =>
  tabDefs.map(t => ({
    ...t,
    total: connectors.value.filter(c => tabFilter[t.key].includes(c.type)).length,
    on: connectors.value.filter(c => tabFilter[t.key].includes(c.type) && c.enabled).length,
  }))
)

function toggleConnector(c) {
  c.enabled = !c.enabled
  // TODO-BE: PATCH /skills/{id}/toggle
}
</script>

<template>
  <div>
    <!-- ==================== 定时任务视图 ==================== -->
    <template v-if="view === 'tasks'">
      <section class="max-w-4xl mx-auto px-4 pt-12 pb-6">
        <div
          class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium tracking-wider uppercase mb-4"
          :style="{ backgroundColor: 'rgba(37, 99, 235, 0.12)', color: 'var(--nav-active)', border: '1px solid rgba(37, 99, 235, 0.3)' }"
        >
          <span class="w-1.5 h-1.5 rounded-full" :style="{ backgroundColor: 'var(--accent)' }"></span>
          GraphClaw · 定时任务
        </div>
        <div class="flex items-end justify-between flex-wrap gap-3">
          <div>
            <h1 class="font-serif text-3xl font-bold m-0" :style="{ color: 'var(--text)' }">到点自动执行</h1>
            <p class="text-sm mt-2 mb-0" :style="{ color: 'var(--text-secondary)' }">
              把重复工作交给时间——检索、汇总、推送都可以排期，结果回传邮件 / 工作台。
            </p>
          </div>
          <div class="text-sm pb-1" :style="{ color: 'var(--text-secondary)' }">
            <b class="text-lg" :style="{ color: 'var(--nav-active)' }">{{ tasksOn }}</b>
            <span class="ml-1">/ {{ tasks.length }} 项运行中</span>
          </div>
        </div>
      </section>

      <section class="max-w-4xl mx-auto px-4 pb-14">
        <div class="rounded-2xl border" :style="{ backgroundColor: 'var(--bg)', borderColor: 'var(--border)' }">
          <div class="flex items-center justify-between px-5 py-4 border-b" :style="{ borderColor: 'var(--border)' }">
            <div>
              <h2 class="font-serif text-base font-bold m-0" :style="{ color: 'var(--text)' }">任务列表</h2>
              <p class="text-xs m-0 mt-0.5" :style="{ color: 'var(--text-muted)' }">到点自动执行，结果可回传邮件/工作台</p>
            </div>
            <button
              @click="showTaskForm = !showTaskForm"
              class="text-sm px-3 py-1.5 rounded-lg text-white cursor-pointer no-underline"
              :style="{ background: 'linear-gradient(135deg, var(--primary), var(--primary-light))' }"
            >{{ showTaskForm ? '收起' : '+ 新建任务' }}</button>
          </div>

          <!-- 新建任务内联表单（mock 提交） -->
          <div v-if="showTaskForm" class="px-5 py-4 border-b space-y-2.5" :style="{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-secondary)' }">
            <input
              v-model="taskForm.name"
              placeholder="任务名称（如：每日法规快报）"
              class="w-full px-3 py-2 rounded-lg border text-sm outline-none"
              :style="{ backgroundColor: 'var(--bg)', borderColor: 'var(--border)', color: 'var(--text)' }"
            />
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="opt in scheduleOptions"
                :key="opt"
                @click="taskForm.schedule = opt"
                class="text-xs px-2.5 py-1 rounded-full border cursor-pointer"
                :style="taskForm.schedule === opt
                  ? { borderColor: 'var(--accent)', color: 'var(--nav-active)', backgroundColor: 'rgba(37, 99, 235, 0.12)' }
                  : { borderColor: 'var(--border)', color: 'var(--text-muted)' }"
              >{{ opt }}</button>
            </div>
            <textarea
              v-model="taskForm.instruction"
              rows="2"
              placeholder="到点执行的指令（如：检索最新法规并生成摘要）"
              class="w-full px-3 py-2 rounded-lg border text-sm outline-none resize-none"
              :style="{ backgroundColor: 'var(--bg)', borderColor: 'var(--border)', color: 'var(--text)' }"
            ></textarea>
            <button
              @click="addTask"
              class="w-full py-2 rounded-lg text-sm font-semibold text-white cursor-pointer"
              :style="{ background: 'linear-gradient(135deg, var(--primary), var(--primary-light))' }"
            >创建任务</button>
          </div>

          <ul class="m-0 p-0 list-none">
            <li
              v-for="t in tasks"
              :key="t.id"
              class="px-5 py-3.5 border-b last:border-b-0 flex items-center gap-3"
              :style="{ borderColor: 'var(--border)' }"
            >
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="text-sm font-medium" :style="{ color: t.enabled ? 'var(--text)' : 'var(--text-muted)' }">{{ t.name }}</span>
                  <span
                    class="text-xs px-2 py-0.5 rounded-md"
                    :style="{ backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-secondary)' }"
                  >{{ t.schedule }}</span>
                  <span
                    class="text-xs px-2 py-0.5 rounded-md"
                    :style="t.last_result === 'success'
                      ? { backgroundColor: 'rgba(47, 133, 90, 0.12)', color: '#2f855a' }
                      : t.last_result === 'failed'
                        ? { backgroundColor: 'rgba(220, 38, 38, 0.1)', color: '#dc2626' }
                        : { backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-muted)' }"
                  >{{ resultLabel[t.last_result] }}</span>
                </div>
                <p class="text-xs m-0 mt-1 truncate" :style="{ color: 'var(--text-muted)' }">
                  {{ t.instruction }} · 下次：{{ t.next_run }}
                </p>
              </div>
              <!-- 启停开关 -->
              <button
                @click="toggleTask(t)"
                class="w-9 h-5 rounded-full relative shrink-0 cursor-pointer border-0 transition-colors"
                :style="{ backgroundColor: t.enabled ? 'var(--primary-light)' : 'var(--bg-tertiary)' }"
                :title="t.enabled ? '暂停任务' : '启用任务'"
              >
                <span
                  class="absolute top-0.5 w-3.5 h-3.5 rounded-full bg-white transition-all"
                  :style="{ left: t.enabled ? '18px' : '3px', boxShadow: '0 1px 2px rgba(0,0,0,0.25)' }"
                ></span>
              </button>
              <button
                @click="removeTask(t)"
                class="text-xs px-1.5 cursor-pointer shrink-0 border-0 bg-transparent"
                :style="{ color: 'var(--text-muted)' }"
                title="删除任务"
              >✕</button>
            </li>
          </ul>
        </div>
      </section>
    </template>

    <!-- ==================== 技能连接器视图（三 tab） ==================== -->
    <template v-else>
      <section class="max-w-4xl mx-auto px-4 pt-12 pb-6">
        <div
          class="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium tracking-wider uppercase mb-4"
          :style="{ backgroundColor: 'rgba(37, 99, 235, 0.12)', color: 'var(--nav-active)', border: '1px solid rgba(37, 99, 235, 0.3)' }"
        >
          <span class="w-1.5 h-1.5 rounded-full" :style="{ backgroundColor: 'var(--accent)' }"></span>
          GraphClaw · 技能连接器 <span class="normal-case">BETA</span>
        </div>
        <h1 class="font-serif text-3xl font-bold m-0" :style="{ color: 'var(--text)' }">给 Agent 装上能力</h1>
        <p class="text-sm mt-2 mb-0" :style="{ color: 'var(--text-secondary)' }">
          Skills、MCP 连接器与插件装上即用，主页对话与定时任务都可挂载。
        </p>

        <!-- 三 tab（Trae 市场式）+ 右侧搜索框 -->
        <div class="flex items-end justify-between mt-6 border-b" :style="{ borderColor: 'var(--border)' }">
          <div class="flex items-center gap-1">
            <button
              v-for="t in tabMeta"
              :key="t.key"
              @click="skillTab = t.key"
              class="px-4 py-2.5 text-sm cursor-pointer bg-transparent border-0 border-b-2 -mb-px transition-colors"
              :style="skillTab === t.key
                ? { color: 'var(--nav-active)', borderColor: 'var(--accent)', fontWeight: 600 }
                : { color: 'var(--text-muted)', borderColor: 'transparent' }"
            >
              {{ t.label }}
              <span
                class="inline-block ml-1.5 px-1.5 rounded-full text-xs align-middle"
                :style="skillTab === t.key
                  ? { backgroundColor: 'rgba(37, 99, 235, 0.15)', color: 'var(--nav-active)' }
                  : { backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-muted)' }"
              >{{ t.on }}/{{ t.total }}</span>
            </button>
          </div>
          <input
            v-model="search"
            placeholder="搜索名称或描述…"
            class="w-44 px-3 py-1.5 rounded-lg border text-xs outline-none mb-1.5"
            :style="{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--border)', color: 'var(--text)' }"
          />
        </div>
      </section>

      <section class="max-w-4xl mx-auto px-4 pb-14">
        <!-- 搜索无结果 -->
        <p v-if="!shownConnectors.length" class="py-10 text-center text-sm m-0" :style="{ color: 'var(--text-muted)' }">
          没有匹配「{{ search }}」的连接器
        </p>

        <!-- MCP tab 分本地/远程两组；其他 tab 单组渲染 -->
        <template v-for="g in (skillTab === 'mcp' ? mcpGroups : [{ key: 'all', label: '', items: shownConnectors }])" :key="g.key">
          <div v-if="g.label" class="flex items-baseline gap-2 mt-6 first:mt-0">
            <h3 class="text-sm font-semibold m-0" :style="{ color: 'var(--text)' }">{{ g.label }}</h3>
            <span class="text-xs" :style="{ color: 'var(--text-muted)' }">{{ g.hint }} · {{ g.items.length }} 个</span>
          </div>

          <!-- 卡片网格（Trae 市场卡片风） -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3" :class="g.label ? 'mt-3' : 'mt-4'">
            <div
              v-for="c in g.items"
              :key="c.id"
              class="rounded-xl px-4 py-3.5 transition-colors"
              :style="{
                backgroundColor: 'var(--bg)',
                border: c.enabled ? '1.5px solid var(--accent-light)' : '1px solid var(--border)',
              }"
            >
              <div class="flex items-center gap-2 flex-wrap">
                <span class="text-sm font-semibold" :style="{ color: c.enabled ? 'var(--text)' : 'var(--text-secondary)' }">{{ c.name }}</span>
                <span
                  class="text-xs px-2 py-0.5 rounded-md font-medium"
                  :style="{ backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-secondary)' }"
                >{{ c.type }}</span>
                <span
                  v-if="c.scope"
                  class="text-xs px-1.5 py-0.5 rounded"
                  :style="{ backgroundColor: 'var(--bg-secondary)', border: '1px solid var(--border)', color: 'var(--text-muted)' }"
                >{{ scopeLabel[c.scope] }}</span>
              </div>
              <p class="text-xs leading-relaxed m-0 mt-1.5" :style="{ color: 'var(--text-muted)' }">{{ c.desc }}</p>
              <div class="flex items-center justify-between mt-3">
                <span class="text-xs" :style="{ color: c.enabled ? 'var(--text)' : 'var(--text-muted)' }">{{ c.enabled ? '已启用' : '未启用' }}</span>
                <button
                  @click="toggleConnector(c)"
                  class="w-9 h-5 rounded-full relative shrink-0 cursor-pointer border-0 transition-colors"
                  :style="{ backgroundColor: c.enabled ? 'var(--primary-light)' : 'var(--bg-tertiary)' }"
                  :title="c.enabled ? '停用' : '启用'"
                >
                  <span
                    class="absolute top-0.5 w-3.5 h-3.5 rounded-full bg-white transition-all"
                    :style="{ left: c.enabled ? '18px' : '3px', boxShadow: '0 1px 2px rgba(0,0,0,0.25)' }"
                  ></span>
                </button>
              </div>
            </div>
          </div>
        </template>

        <div class="rounded-xl px-5 py-4 mt-7" :style="{ backgroundColor: 'var(--bg-secondary)', border: '1px solid var(--border)' }">
          <p class="text-xs m-0" :style="{ color: 'var(--text-muted)' }">
            装上即用 · 主页对话与定时任务均可挂载 · TODO-BE: GET/PATCH /api/v1/graphclaw/skills
          </p>
        </div>
      </section>
    </template>
  </div>
</template>
