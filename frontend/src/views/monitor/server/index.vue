<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { serverInfo, type ServerInfo } from '@/api/monitor'
import { formatBytes, formatUptime } from '@/utils/format'

const loading = ref(false)
const info = ref<ServerInfo>()

async function load() {
  loading.value = true
  try {
    info.value = await serverInfo()
  } finally {
    loading.value = false
  }
}

const memoryPercent = computed(() => {
  if (!info.value?.jvmMaxMemory) return 0
  return Math.min(100, Math.round((info.value.jvmUsedMemory / info.value.jvmMaxMemory) * 100))
})

onMounted(load)

defineExpose({ load })
</script>

<template>
  <div v-loading="loading" class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">服务器监控</h2>
        <p class="ws-sub">实时查看当前服务进程的 CPU、内存、线程与运行时长等运行状态。</p>
      </div>
      <div class="ws-head-actions">
        <el-button :loading="loading" @click="load">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div v-if="info" class="monitor-board">
      <div class="status-strip">
        <div class="status-strip__left">
          <span class="status-led"></span>
          <div>
            <strong>服务节点运行中</strong>
            <span>runtime · {{ info.osName }} · {{ info.jvmVersion }}</span>
          </div>
        </div>
        <div class="status-strip__right">
          <span class="status-strip__label">运行时长</span>
          <strong class="status-strip__uptime">{{ formatUptime(info.uptimeMillis) }}</strong>
        </div>
      </div>

      <div class="metric-grid">
        <section class="metric-card">
          <header class="metric-card__head">
            <span class="ws-tile ws-tile--amber"><el-icon><Cpu /></el-icon></span>
            <div>
              <span class="metric-card__eyebrow">CPU / 系统</span>
              <h3>计算资源</h3>
            </div>
          </header>
          <div class="metric-hero">
            <strong>{{ info.availableProcessors }}</strong>
            <span>可用处理器核心</span>
          </div>
          <dl class="metric-list">
            <div>
              <dt>系统负载</dt>
              <dd>{{ info.systemLoadAverage.toFixed(2) }}</dd>
            </div>
            <div>
              <dt>操作系统</dt>
              <dd>{{ info.osName }}</dd>
            </div>
          </dl>
        </section>

        <section class="metric-card">
          <header class="metric-card__head">
            <span class="ws-tile ws-tile--blue"><el-icon><DataLine /></el-icon></span>
            <div>
              <span class="metric-card__eyebrow">MEMORY</span>
              <h3>内存使用</h3>
            </div>
          </header>
          <div class="metric-hero">
            <strong>{{ formatBytes(info.jvmUsedMemory) }}</strong>
            <span>当前已用内存</span>
          </div>
          <div class="memory-bar">
            <div class="memory-bar__track">
              <div class="memory-bar__fill" :style="{ width: memoryPercent + '%' }"></div>
            </div>
            <span class="memory-bar__percent">{{ memoryPercent }}%</span>
          </div>
          <dl class="metric-list">
            <div>
              <dt>已用</dt>
              <dd>{{ formatBytes(info.jvmUsedMemory) }}</dd>
            </div>
            <div>
              <dt>已分配</dt>
              <dd>{{ formatBytes(info.jvmTotalMemory) }}</dd>
            </div>
            <div>
              <dt>最大</dt>
              <dd>{{ formatBytes(info.jvmMaxMemory) }}</dd>
            </div>
          </dl>
        </section>

        <section class="metric-card">
          <header class="metric-card__head">
            <span class="ws-tile ws-tile--purple"><el-icon><Monitor /></el-icon></span>
            <div>
              <span class="metric-card__eyebrow">RUNTIME</span>
              <h3>运行信息</h3>
            </div>
          </header>
          <div class="metric-hero">
            <strong>{{ formatUptime(info.uptimeMillis) }}</strong>
            <span>服务已运行时长</span>
          </div>
          <dl class="metric-list">
            <div>
              <dt>运行环境版本</dt>
              <dd class="metric-list__mono">{{ info.jvmVersion }}</dd>
            </div>
            <div>
              <dt>活跃线程</dt>
              <dd>{{ info.threadCount }} / 峰值 {{ info.peakThreadCount }}</dd>
            </div>
            <div>
              <dt>服务节点</dt>
              <dd class="metric-list__mono">web-framework</dd>
            </div>
          </dl>
        </section>
      </div>
    </div>

    <div v-else class="ws-card">
      <div class="ws-empty">
        <span class="ws-empty__icon"><el-icon><Monitor /></el-icon></span>
        <span>正在读取服务器状态…</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.monitor-board {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.status-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding: 16px 20px;
  border-radius: 14px;
  color: #fff;
  background:
    radial-gradient(90% 120% at 0% 0%, rgba(224, 147, 46, 0.18), transparent 55%),
    linear-gradient(135deg, #1b2635 0%, #121a24 100%);
  border: 1px solid rgba(255, 255, 255, 0.06);
  box-shadow: 0 14px 30px -18px rgba(15, 23, 32, 0.55);
}

.status-strip__left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-led {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #2e9e6b;
  box-shadow: 0 0 0 4px rgba(46, 158, 107, 0.18), 0 0 12px rgba(46, 158, 107, 0.7);
  flex-shrink: 0;
}

.status-strip__left strong {
  display: block;
  font-size: 14.5px;
  font-weight: 600;
}

.status-strip__left span {
  display: block;
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: rgba(255, 255, 255, 0.45);
}

.status-strip__right {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.status-strip__label {
  font-size: 11.5px;
  color: rgba(255, 255, 255, 0.45);
}

.status-strip__uptime {
  font-family: var(--font-mono);
  font-size: 16px;
  font-weight: 500;
  color: #f4c27a;
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.metric-card {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 20px;
  border-radius: 14px;
  background: var(--rack-surface);
  border: 1px solid var(--rack-line);
  transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}

.metric-card:hover {
  border-color: #c9d3de;
  box-shadow: 0 14px 30px -22px rgba(20, 30, 42, 0.35);
  transform: translateY(-1px);
}

.metric-card__head {
  display: flex;
  align-items: center;
  gap: 11px;
}

.metric-card__eyebrow {
  display: block;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  color: #9aa5b3;
}

.metric-card__head h3 {
  margin: 2px 0 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--rack-ink);
}

.metric-hero {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.metric-hero strong {
  font-family: var(--font-mono);
  font-size: 26px;
  font-weight: 600;
  line-height: 1.15;
  color: var(--rack-ink);
}

.metric-hero span {
  font-size: 11.5px;
  color: var(--rack-ink-muted);
}

.metric-list {
  display: flex;
  flex-direction: column;
  gap: 0;
  margin: 0;
  border-top: 1px solid #eef2f6;
}

.metric-list > div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 0;
  border-bottom: 1px solid #eef2f6;
}

.metric-list > div:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.metric-list dt {
  font-size: 12px;
  color: var(--rack-ink-muted);
  flex-shrink: 0;
}

.metric-list dd {
  margin: 0;
  font-size: 12.5px;
  color: var(--rack-ink);
  text-align: right;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.metric-list__mono {
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.memory-bar {
  display: flex;
  align-items: center;
  gap: 10px;
}

.memory-bar__track {
  flex: 1;
  height: 8px;
  border-radius: 6px;
  background: #eef2f6;
  overflow: hidden;
}

.memory-bar__fill {
  height: 100%;
  border-radius: 6px;
  background: linear-gradient(90deg, #f4c27a, var(--rack-signal));
  transition: width 0.5s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.memory-bar__percent {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: #b26d12;
  flex-shrink: 0;
}

@media (max-width: 1100px) {
  .metric-grid {
    grid-template-columns: 1fr;
  }
}
</style>
