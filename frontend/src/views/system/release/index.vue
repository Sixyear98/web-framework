<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  currentRelease,
  releaseInfo,
  releaseTask,
  startRelease,
  type ReleaseBranchInfo,
  type ReleaseStage,
  type ReleaseTask,
} from '@/api/release'

const info = ref<ReleaseBranchInfo | null>(null)
const loadingInfo = ref(false)
const branch = ref('')
const starting = ref(false)

const task = ref<ReleaseTask | null>(null)
const logs = ref<string[]>([])
const offset = ref(0)
const autoScroll = ref(true)
const logBoxRef = ref<HTMLElement>()

let pollTimer: number | undefined

const running = computed(() => task.value?.status === 'running')
const canStart = computed(() => !!branch.value.trim() && !running.value && !starting.value)

const STEPS: Array<{ stage: ReleaseStage; title: string; hint: string }> = [
  { stage: 'git', title: '更新分支', hint: 'git fetch / checkout' },
  { stage: 'backend', title: '构建后端', hint: 'manage.py check + 打包 zip' },
  { stage: 'frontend', title: '构建前端', hint: 'npm install / npm run build' },
  { stage: 'publish', title: '发布产物', hint: '复制 dist & 后端包 / 部署命令' },
]
const STAGE_ORDER: Record<ReleaseStage, number> = {
  prepare: 0,
  git: 0,
  backend: 1,
  frontend: 2,
  publish: 3,
  done: 4,
}

const activeStageIndex = computed(() => {
  if (!task.value) return -1
  if (task.value.status === 'success') return STEPS.length
  return STAGE_ORDER[task.value.stage] ?? 0
})

function stepState(index: number): 'done' | 'active' | 'failed' | 'pending' {
  if (!task.value) return 'pending'
  if (task.value.status === 'success') return 'done'
  if (task.value.status === 'failed') {
    if (index < activeStageIndex.value) return 'done'
    if (index === activeStageIndex.value) return 'failed'
    return 'pending'
  }
  if (index < activeStageIndex.value) return 'done'
  if (index === activeStageIndex.value) return 'active'
  return 'pending'
}

function stepStateLabel(index: number): string {
  const state = stepState(index)
  if (state === 'done') return '已完成'
  if (state === 'active') return '进行中'
  if (state === 'failed') return '失败'
  return '等待'
}

const statusMeta = computed(() => {
  if (!task.value) return { label: '待发布', tone: 'gray' }
  if (task.value.status === 'running') return { label: '进行中', tone: 'amber' }
  if (task.value.status === 'success') return { label: '成功', tone: 'green' }
  return { label: '失败', tone: 'red' }
})

function lineClass(line: string) {
  if (line.includes('✘') || line.includes('失败') || /error/i.test(line)) return 'log-line--error'
  if (line.includes('✔') || line.includes('完成') || line.includes('success')) return 'log-line--success'
  if (line.startsWith('$ ')) return 'log-line--cmd'
  if (line.includes('━━━━━━')) return 'log-line--step'
  if (line.startsWith('[')) return 'log-line--meta'
  return ''
}

function scrollToBottom() {
  nextTick(() => {
    const box = logBoxRef.value
    if (box && autoScroll.value) {
      box.scrollTop = box.scrollHeight
    }
  })
}

function handleLogScroll() {
  const box = logBoxRef.value
  if (!box) return
  autoScroll.value = box.scrollHeight - box.scrollTop - box.clientHeight < 40
}

async function loadInfo() {
  loadingInfo.value = true
  try {
    info.value = await releaseInfo()
    if (!branch.value) {
      branch.value = info.value.currentBranch || info.value.branches[0] || ''
    }
  } finally {
    loadingInfo.value = false
  }
}

function stopPolling() {
  if (pollTimer !== undefined) {
    window.clearInterval(pollTimer)
    pollTimer = undefined
  }
}

async function pollTask() {
  const current = task.value
  if (!current) return
  try {
    const snapshot = await releaseTask(current.id, offset.value)
    task.value = snapshot.task
    if (snapshot.lines.length) {
      logs.value.push(...snapshot.lines)
      offset.value = snapshot.nextOffset
      scrollToBottom()
    }
    if (snapshot.task.status !== 'running') {
      stopPolling()
      if (snapshot.task.status === 'success') {
        ElMessage.success('发布成功')
      } else {
        ElMessage.error('发布失败，请查看日志')
      }
    }
  } catch {
    stopPolling()
  }
}

function startPolling() {
  stopPolling()
  pollTimer = window.setInterval(pollTask, 500)
}

async function loadCurrent() {
  const snapshot = await currentRelease()
  if (!snapshot) return
  task.value = snapshot.task
  logs.value = [...snapshot.lines]
  offset.value = snapshot.nextOffset
  scrollToBottom()
  if (snapshot.task.status === 'running') {
    startPolling()
  }
}

async function handleStart() {
  const value = branch.value.trim()
  if (!value) {
    ElMessage.warning('请输入或选择 Git 分支')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确认发布分支「${value}」？将拉取最新代码、构建前端并执行发布流程。`,
      '后台发布',
      { type: 'warning', confirmButtonText: '开始发布', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  starting.value = true
  try {
    logs.value = []
    offset.value = 0
    task.value = null
    autoScroll.value = true
    const snapshot = await startRelease(value)
    task.value = snapshot.task
    logs.value = [...snapshot.lines]
    offset.value = snapshot.nextOffset
    scrollToBottom()
    startPolling()
  } finally {
    starting.value = false
  }
}

async function copyLogs() {
  const text = logs.value.join('\n')
  if (!text) {
    ElMessage.info('暂无可复制的日志')
    return
  }
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('日志已复制')
  } catch {
    ElMessage.warning('复制失败，请手动选择日志文本')
  }
}

function clearLogs() {
  logs.value = []
}

onMounted(async () => {
  await Promise.all([loadInfo(), loadCurrent()])
})

onBeforeUnmount(stopPolling)
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">后台发布</h2>
        <p class="ws-sub">输入 Git 分支并自动更新代码、构建前端产物、执行发布，全过程日志实时输出。</p>
      </div>
      <div class="ws-head-actions">
        <el-button :loading="loadingInfo" @click="loadInfo">
          <el-icon><Refresh /></el-icon>
          刷新分支
        </el-button>
      </div>
    </div>

    <div class="release-grid">
      <div class="ws-card release-config">
        <div class="release-config__head">
          <div class="release-config__title">
            <span class="ws-tile ws-tile--amber"><el-icon><Promotion /></el-icon></span>
            <div>
              <strong>发布配置</strong>
              <span>选择目标分支后开始自动发布</span>
            </div>
          </div>
          <span class="ws-pill" :class="info?.repoReady ? 'ws-pill--green' : 'ws-pill--amber'">
            <span class="ws-dot"></span>
            {{ info?.repoReady ? 'Git 仓库已就绪' : 'Git 仓库不可用' }}
          </span>
        </div>

        <div v-if="info && !info.repoReady" class="repo-warning">
          <el-icon><WarningFilled /></el-icon>
          <span>{{ info.message || '当前目录不是 Git 仓库，请通过环境变量 WEB_RELEASE_REPO_DIR 配置仓库路径' }}</span>
        </div>

        <div class="branch-row">
          <div class="branch-row__field">
            <label class="branch-label">Git 分支</label>
            <el-select
              v-model="branch"
              filterable
              allow-create
              default-first-option
              clearable
              class="branch-select"
              placeholder="输入或选择 Git 分支，例如 main"
              :disabled="running"
              :loading="loadingInfo"
            >
              <template #prefix>
                <el-icon><Share /></el-icon>
              </template>
              <el-option v-for="item in info?.branches || []" :key="item" :label="item" :value="item">
                <div class="branch-option">
                  <span>{{ item }}</span>
                  <span v-if="item === info?.currentBranch" class="branch-option__current">当前</span>
                </div>
              </el-option>
            </el-select>
          </div>

          <button
            v-permission="'system:release:execute'"
            type="button"
            class="release-btn"
            :disabled="!canStart"
            @click="handleStart"
          >
            <el-icon :class="{ 'is-spinning': running || starting }">
              <component :is="running || starting ? 'Loading' : 'Promotion'" />
            </el-icon>
            <span>{{ running ? '发布中…' : starting ? '正在启动…' : '开始发布' }}</span>
          </button>
        </div>

        <div v-if="info" class="release-meta">
          <div class="release-meta__item">
            <span>仓库目录</span>
            <code>{{ info.repoDir }}</code>
          </div>
          <div class="release-meta__item">
            <span>当前分支</span>
            <code>{{ info.currentBranch || '—' }}</code>
          </div>
          <div class="release-meta__item">
            <span>后端目录</span>
            <code>{{ info.backendDir }}</code>
          </div>
          <div class="release-meta__item">
            <span>后端产物目录</span>
            <code>{{ info.backendDistDir }}</code>
          </div>
          <div class="release-meta__item">
            <span>前端目录</span>
            <code>{{ info.frontendDir }}</code>
          </div>
          <div class="release-meta__item">
            <span>远端名称</span>
            <code>{{ info.remote }}</code>
          </div>
          <div class="release-meta__item">
            <span>产物发布目录</span>
            <code>{{ info.publishDir || '未配置（仅打包，不复制）' }}</code>
          </div>
          <div class="release-meta__item">
            <span>附加发布命令</span>
            <code>{{ info.hasDeployCommand ? '已配置' : '未配置' }}</code>
          </div>
        </div>
      </div>

      <div class="ws-card release-stages">
        <div class="release-stages__head">
          <strong>发布流程</strong>
          <span v-if="task" class="release-stages__task">
            分支 <code>{{ task.branch }}</code>
            <i>·</i>
            #{{ task.id }}
          </span>
        </div>
        <div class="stages">
          <div v-for="(step, index) in STEPS" :key="step.stage" class="stage" :class="`is-${stepState(index)}`">
            <span class="stage__dot">
              <el-icon v-if="stepState(index) === 'done'"><Check /></el-icon>
              <el-icon v-else-if="stepState(index) === 'failed'"><CloseBold /></el-icon>
              <el-icon v-else-if="stepState(index) === 'active'" class="is-spinning"><Loading /></el-icon>
              <span v-else>{{ index + 1 }}</span>
            </span>
            <div class="stage__text">
              <strong>{{ step.title }}</strong>
              <span>{{ step.hint }}</span>
            </div>
            <span class="stage__state">{{ stepStateLabel(index) }}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="log-panel">
      <div class="log-panel__head">
        <div class="log-panel__left">
          <span class="terminal-dots" aria-hidden="true"><i></i><i></i><i></i></span>
          <div class="log-panel__title">
            <strong>发布日志</strong>
            <span v-if="task">
              {{ task.branch }} · 开始于 {{ task.startedAt }}
              <template v-if="task.finishedAt"> · 结束于 {{ task.finishedAt }}</template>
            </span>
            <span v-else>等待开始发布</span>
          </div>
        </div>
        <div class="log-panel__right">
          <span class="ws-pill status-pill" :class="`ws-pill--${statusMeta.tone}`">
            <span v-if="running" class="status-spinner"></span>
            <span v-else class="ws-dot"></span>
            {{ statusMeta.label }}
          </span>
          <label class="auto-scroll">
            <input v-model="autoScroll" type="checkbox" />
            <span>自动滚动</span>
          </label>
          <button type="button" class="log-tool-btn" title="复制日志" @click="copyLogs">
            <el-icon><CopyDocument /></el-icon>
          </button>
          <button type="button" class="log-tool-btn" title="清空日志" @click="clearLogs">
            <el-icon><Delete /></el-icon>
          </button>
        </div>
      </div>

      <div ref="logBoxRef" class="log-panel__body" @scroll.passive="handleLogScroll">
        <template v-if="logs.length">
          <div v-for="(line, index) in logs" :key="index" class="log-line" :class="lineClass(line)">
            <span class="log-line__no">{{ index + 1 }}</span>
            <span class="log-line__text">{{ line || ' ' }}</span>
          </div>
          <div v-if="running" class="log-cursor">
            <span class="log-cursor__line"></span>
          </div>
        </template>
        <div v-else class="log-empty">
          <div class="log-empty__icon"><el-icon><Promotion /></el-icon></div>
          <strong>等待发布任务</strong>
          <span>输入 Git 分支并点击「开始发布」，完整的更新、构建与发布日志将实时显示在这里。</span>
        </div>
      </div>

      <div v-if="task" class="log-panel__foot">
        <span>任务 ID：{{ task.id }}</span>
        <span>操作人：{{ task.operator }}</span>
        <span>阶段：{{ task.status === 'success' ? '已完成' : task.status === 'failed' ? '已失败' : '执行中' }}</span>
        <span v-if="task.exitCode !== null">退出码：{{ task.exitCode }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.release-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(320px, 0.75fr);
  gap: 16px;
  align-items: stretch;
}

.release-config {
  padding: 18px 20px;
}

.release-config__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.release-config__title {
  display: flex;
  align-items: center;
  gap: 11px;
}

.release-config__title strong {
  display: block;
  font-size: 14px;
  color: var(--rack-ink);
}

.release-config__title span {
  display: block;
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--rack-ink-muted);
}

.repo-warning {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  margin-bottom: 14px;
  border-radius: 10px;
  background: #fff8eb;
  border: 1px solid #f3dcb8;
  color: #9a5d0f;
  font-size: 12px;
  line-height: 1.6;
}

.branch-row {
  display: flex;
  align-items: flex-end;
  gap: 12px;
}

.branch-row__field {
  flex: 1;
  min-width: 0;
}

.branch-label {
  display: block;
  margin-bottom: 7px;
  font-size: 12.5px;
  color: #4b5a6b;
}

.branch-select {
  width: 100%;
}

.branch-select :deep(.el-select__wrapper) {
  min-height: 44px;
  border-radius: 11px;
  box-shadow: 0 0 0 1px var(--rack-line) inset;
  font-family: var(--font-mono);
  font-size: 13px;
}

.branch-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
  font-family: var(--font-mono);
  font-size: 12.5px;
}

.branch-option__current {
  font-family: var(--font-sans);
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 999px;
  background: #eaf7f1;
  color: #237a56;
}

.release-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 44px;
  padding: 0 20px;
  border-radius: 11px;
  border: 1px solid rgba(255, 255, 255, 0.06);
  background: linear-gradient(135deg, #1d2938 0%, #111a24 100%);
  color: #fff;
  font-family: inherit;
  font-size: 13.5px;
  font-weight: 500;
  letter-spacing: 0.03em;
  cursor: pointer;
  white-space: nowrap;
  box-shadow: 0 14px 26px -16px rgba(15, 23, 32, 0.65);
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease, opacity 0.18s ease;
}

.release-btn .el-icon {
  color: #f4c27a;
  font-size: 16px;
}

.release-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  border-color: rgba(224, 147, 46, 0.45);
  box-shadow: 0 18px 30px -16px rgba(15, 23, 32, 0.75);
}

.release-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.release-btn:focus-visible {
  outline: 2px solid var(--rack-signal);
  outline-offset: 2px;
}

.release-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 18px;
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid #eef2f6;
}

.release-meta__item {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.release-meta__item span {
  font-size: 11px;
  color: #8a96a5;
}

.release-meta__item code {
  font-family: var(--font-mono);
  font-size: 11px;
  color: #526174;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.release-stages {
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
}

.release-stages__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 18px;
}

.release-stages__head strong {
  font-size: 14px;
  color: var(--rack-ink);
}

.release-stages__task {
  font-size: 11.5px;
  color: #8a96a5;
}

.release-stages__task code {
  font-family: var(--font-mono);
  color: #526174;
}

.release-stages__task i {
  margin: 0 5px;
  font-style: normal;
  color: #c3ccd6;
}

.stages {
  display: flex;
  flex-direction: column;
  gap: 9px;
  flex: 1;
  justify-content: center;
}

.stage {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 9px 11px;
  border-radius: 11px;
  border: 1px solid #e8edf3;
  background: #fafbfd;
  transition: border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease;
}

.stage.is-active {
  border-color: rgba(224, 147, 46, 0.45);
  background: #fffbf5;
  box-shadow: 0 0 0 3px rgba(224, 147, 46, 0.09);
}

.stage.is-done {
  border-color: #cfe8dc;
  background: #f7fcf9;
}

.stage.is-failed {
  border-color: #f0c7c3;
  background: #fffafa;
}

.stage__dot {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border-radius: 10px;
  border: 1px solid #dfe6ee;
  background: #f1f4f8;
  color: #8a96a5;
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 600;
  flex-shrink: 0;
  transition: all 0.2s ease;
}

.stage.is-active .stage__dot {
  border-color: var(--rack-signal);
  background: #fff2df;
  color: #b26d12;
  box-shadow: 0 0 0 3px rgba(224, 147, 46, 0.14);
}

.stage.is-done .stage__dot {
  border-color: #bfe4d4;
  background: #eaf7f1;
  color: #237a56;
}

.stage.is-failed .stage__dot {
  border-color: #f0c7c3;
  background: #fdf0ef;
  color: #c2413a;
}

.stage__text {
  flex: 1;
  min-width: 0;
}

.stage__text strong {
  display: block;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--rack-ink);
}

.stage__text span {
  display: block;
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: 9.5px;
  color: #9aa5b3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.stage__state {
  flex-shrink: 0;
  font-size: 11px;
  color: #9aa5b3;
}

.stage.is-active .stage__state { color: #b26d12; }
.stage.is-done .stage__state { color: #237a56; }
.stage.is-failed .stage__state { color: #c2413a; }

.is-spinning {
  animation: spin 0.9s linear infinite;
}

/* ------------------------------ 日志控制台 ------------------------------ */
.log-panel {
  border-radius: 16px;
  overflow: hidden;
  background: #10171f;
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 18px 44px -24px rgba(6, 11, 17, 0.7);
  color: #d7dee8;
}

.log-panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
  padding: 12px 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
  background: linear-gradient(180deg, #17212c 0%, #131b24 100%);
}

.log-panel__left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.terminal-dots {
  display: inline-flex;
  gap: 5px;
  flex-shrink: 0;
}

.terminal-dots i {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #3b4858;
}

.terminal-dots i:nth-child(1) { background: #d66a5f; }
.terminal-dots i:nth-child(2) { background: #e0a23e; }
.terminal-dots i:nth-child(3) { background: #3fae7c; }

.log-panel__title strong {
  display: block;
  font-size: 13px;
  color: #fff;
  letter-spacing: 0.02em;
}

.log-panel__title span {
  display: block;
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: rgba(255, 255, 255, 0.4);
}

.log-panel__right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.status-pill {
  border-color: rgba(255, 255, 255, 0.08);
}

.status-pill.ws-pill--amber { background: rgba(224, 147, 46, 0.18); color: #f4c27a; border-color: rgba(224, 147, 46, 0.32); }
.status-pill.ws-pill--green { background: rgba(46, 158, 107, 0.18); color: #7ed9ad; border-color: rgba(46, 158, 107, 0.32); }
.status-pill.ws-pill--red { background: rgba(214, 72, 63, 0.18); color: #f1958e; border-color: rgba(214, 72, 63, 0.32); }
.status-pill.ws-pill--gray { background: rgba(255, 255, 255, 0.07); color: rgba(255, 255, 255, 0.55); border-color: rgba(255, 255, 255, 0.1); }

.status-spinner {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: 1.5px solid rgba(244, 194, 122, 0.35);
  border-top-color: #f4c27a;
  animation: spin 0.8s linear infinite;
}

.auto-scroll {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: rgba(255, 255, 255, 0.55);
  cursor: pointer;
  user-select: none;
}

.auto-scroll input {
  accent-color: var(--rack-signal);
}

.log-tool-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.09);
  background: rgba(255, 255, 255, 0.04);
  color: rgba(255, 255, 255, 0.62);
  font-size: 13px;
  cursor: pointer;
  transition: background 0.16s ease, color 0.16s ease;
}

.log-tool-btn:hover {
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.log-panel__body {
  height: 420px;
  overflow-y: auto;
  padding: 14px 0 18px;
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.75;
  scrollbar-width: thin;
  scrollbar-color: rgba(255, 255, 255, 0.16) transparent;
}

.log-panel__body::-webkit-scrollbar {
  width: 6px;
}

.log-panel__body::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.16);
  border-radius: 6px;
}

.log-line {
  display: flex;
  gap: 12px;
  padding: 0 18px;
  color: #c7d0dc;
  white-space: pre-wrap;
  word-break: break-word;
}

.log-line:hover {
  background: rgba(255, 255, 255, 0.03);
}

.log-line__no {
  width: 32px;
  flex-shrink: 0;
  text-align: right;
  color: rgba(255, 255, 255, 0.2);
  user-select: none;
}

.log-line__text {
  flex: 1;
  min-width: 0;
}

.log-line--cmd .log-line__text {
  color: #f4c27a;
}

.log-line--step .log-line__text {
  color: #8fb7e8;
  font-weight: 500;
}

.log-line--success .log-line__text {
  color: #7ed9ad;
}

.log-line--error .log-line__text {
  color: #f1958e;
}

.log-line--meta .log-line__text {
  color: #8b98a8;
}

.log-cursor {
  padding: 0 18px 0 62px;
  margin-top: 2px;
}

.log-cursor__line {
  display: inline-block;
  width: 8px;
  height: 14px;
  background: #f4c27a;
  vertical-align: middle;
  animation: blink 1.05s steps(1) infinite;
}

.log-empty {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 0 24px;
  text-align: center;
  font-family: var(--font-sans);
}

.log-empty__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 54px;
  height: 54px;
  border-radius: 17px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #f4c27a;
  font-size: 24px;
  margin-bottom: 4px;
}

.log-empty strong {
  font-size: 13.5px;
  color: rgba(255, 255, 255, 0.82);
  font-weight: 500;
}

.log-empty span {
  max-width: 400px;
  font-size: 12px;
  line-height: 1.7;
  color: rgba(255, 255, 255, 0.38);
}

.log-panel__foot {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
  padding: 9px 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  background: #0d131a;
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: rgba(255, 255, 255, 0.35);
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@keyframes blink {
  50% {
    opacity: 0;
  }
}

@media (max-width: 1100px) {
  .release-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .release-meta {
    grid-template-columns: 1fr;
  }
  .branch-row {
    flex-direction: column;
    align-items: stretch;
  }
  .log-panel__body {
    height: 360px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .is-spinning,
  .status-spinner,
  .log-cursor__line {
    animation: none !important;
  }
}
</style>
