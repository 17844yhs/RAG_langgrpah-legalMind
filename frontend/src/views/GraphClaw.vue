<script setup>
import { ref, computed } from 'vue'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()

// ═══════════════════════════════════════════════════════════════
// GraphClaw — 通用编排 Agent（可装配 MCP / Skills / 工具）
// 当前版本：定时任务 + 技能 两个功能点，数据为前端 mock，
// 后端接入点已标注（TODO-BE），接口就位后替换为 API 调用即可。
// ═══════════════════════════════════════════════════════════════

// ── 定时任务（TODO-BE: GET/POST/PATCH /api/v1/graphclaw/tasks）──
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

// ── 技能（TODO-BE: GET/POST /api/v1/graphclaw/skills）──
// Skill: { id, name, type: 'MCP'|'Skill'|'Tool', desc, enabled }
const skills = ref([
  { id: 's1', name: '法律检索 MCP', type: 'MCP', desc: '连接 LegalMind 知识库：4310 条法条 + 44 篇案例全文', enabled: true },
  { id: 's2', name: '网页搜索', type: 'Tool', desc: '实时联网检索，获取最新资讯与政策动态', enabled: true },
  { id: 's3', name: '文档生成 Skill', type: 'Skill', desc: '按模板产出结构化 Word/PDF 文书', enabled: false },
  { id: 's4', name: '邮件通知 MCP', type: 'MCP', desc: '任务完成后向指定邮箱推送结果摘要', enabled: false },
])

const typeStyle = {
  MCP: { backgroundColor: 'rgba(44, 82, 130, 0.12)', color: 'var(--primary-light)' },
  Skill: { backgroundColor: 'rgba(201, 168, 76, 0.15)', color: 'var(--nav-active)' },
  Tool: { backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-secondary)' },
}

function toggleSkill(s) {
  s.enabled = !s.enabled
  // TODO-BE: PATCH /skills/{id}/toggle
}

const stats = computed(() => ({
  tasksOn: tasks.value.filter(t => t.enabled).length,
  skillsOn: skills.value.filter(s => s.enabled).length,
}))
</script>

<template>
  <div>
    <!-- ==================== Hero（WorkBuddy 风格：居中标题） ==================== -->
    <section class="max-w-4xl mx-auto px-4 pt-14 pb-8 text-center">
      <div
        class="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-medium tracking-wider uppercase mb-5"
        :style="{ backgroundColor: 'rgba(201, 168, 76, 0.12)', color: 'var(--nav-active)', border: '1px solid rgba(201, 168, 76, 0.3)' }"
      >
        <span class="w-1.5 h-1.5 rounded-full" :style="{ backgroundColor: 'var(--accent)' }"></span>
        通用编排 Agent
      </div>

      <h1 class="font-serif text-4xl md:text-5xl font-bold mb-4" :style="{ color: 'var(--text)' }">
        GraphClaw，帮你做
      </h1>
      <p class="text-base md:text-lg mb-8" :style="{ color: 'var(--text-secondary)' }">
        能装 <b>MCP</b>、<b>Skills</b> 与工具的开放智能体——把重复工作交给定时任务，把能力装进技能库。
      </p>

      <!-- 对话输入框（占位）：对话能力后接，先立住版面 -->
      <div
        class="rounded-2xl border px-5 py-4 text-left text-sm"
        :style="{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--border)', color: 'var(--text-muted)' }"
      >
        今天帮你做些什么？<span class="opacity-70">/ 调用技能与指令 · 对话能力即将上线</span>
      </div>

      <!-- 速览统计 -->
      <div class="flex items-center justify-center gap-6 mt-5 text-sm" :style="{ color: 'var(--text-secondary)' }">
        <span>定时任务 <b :style="{ color: 'var(--nav-active)' }">{{ stats.tasksOn }}</b> 项运行中</span>
        <span class="w-px h-4" :style="{ backgroundColor: 'var(--border)' }"></span>
        <span>技能 <b :style="{ color: 'var(--nav-active)' }">{{ stats.skillsOn }}</b> 项已启用</span>
      </div>
    </section>

    <!-- ==================== 双功能块 ==================== -->
    <section class="max-w-6xl mx-auto px-4 pb-16 grid lg:grid-cols-2 gap-5 items-start">
      <!-- ── 定时任务 ── -->
      <div class="rounded-2xl border" :style="{ backgroundColor: 'var(--bg)', borderColor: 'var(--border)' }">
        <div class="flex items-center justify-between px-5 py-4 border-b" :style="{ borderColor: 'var(--border)' }">
          <div>
            <h2 class="font-serif text-base font-bold m-0" :style="{ color: 'var(--text)' }">定时任务</h2>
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
                ? { borderColor: 'var(--accent)', color: 'var(--nav-active)', backgroundColor: 'rgba(201, 168, 76, 0.12)' }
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

      <!-- ── 技能 ── -->
      <div class="rounded-2xl border" :style="{ backgroundColor: 'var(--bg)', borderColor: 'var(--border)' }">
        <div class="flex items-center justify-between px-5 py-4 border-b" :style="{ borderColor: 'var(--border)' }">
          <div>
            <h2 class="font-serif text-base font-bold m-0" :style="{ color: 'var(--text)' }">技能库</h2>
            <p class="text-xs m-0 mt-0.5" :style="{ color: 'var(--text-muted)' }">MCP 连接器 · Skills · 工具，装上即用</p>
          </div>
          <button
            disabled
            class="text-sm px-3 py-1.5 rounded-lg border cursor-not-allowed"
            :style="{ borderColor: 'var(--border)', color: 'var(--text-muted)' }"
          >+ 添加技能</button>
        </div>

        <ul class="m-0 p-0 list-none">
          <li
            v-for="s in skills"
            :key="s.id"
            class="px-5 py-3.5 border-b last:border-b-0 flex items-center gap-3"
            :style="{ borderColor: 'var(--border)' }"
          >
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="text-sm font-medium" :style="{ color: s.enabled ? 'var(--text)' : 'var(--text-muted)' }">{{ s.name }}</span>
                <span
                  class="text-xs px-2 py-0.5 rounded-md font-medium"
                  :style="typeStyle[s.type]"
                >{{ s.type }}</span>
              </div>
              <p class="text-xs m-0 mt-1" :style="{ color: 'var(--text-muted)' }">{{ s.desc }}</p>
            </div>
            <button
              @click="toggleSkill(s)"
              class="w-9 h-5 rounded-full relative shrink-0 cursor-pointer border-0 transition-colors"
              :style="{ backgroundColor: s.enabled ? 'var(--primary-light)' : 'var(--bg-tertiary)' }"
              :title="s.enabled ? '停用技能' : '启用技能'"
            >
              <span
                class="absolute top-0.5 w-3.5 h-3.5 rounded-full bg-white transition-all"
                :style="{ left: s.enabled ? '18px' : '3px', boxShadow: '0 1px 2px rgba(0,0,0,0.25)' }"
              ></span>
            </button>
          </li>
        </ul>
      </div>
    </section>
  </div>
</template>
