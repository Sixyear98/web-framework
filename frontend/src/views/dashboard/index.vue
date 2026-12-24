<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/store/auth'
import { usePermissionStore } from '@/store/permission'
import { healthStatus, onlineUsers, serverInfo, type HealthStatus, type ServerInfo } from '@/api/monitor'
import { pageOperLogs, type SysOperLog } from '@/api/log'
import { pageNotices, type SysNotice } from '@/api/notice'
import { formatBytes, formatUptime } from '@/utils/format'
import RackClock from './RackClock.vue'

const authStore = useAuthStore()
const permissionStore = usePermissionStore()

const info = ref<ServerInfo>()
const health = ref<HealthStatus>()
const onlineCount = ref<number>()
const recentLogs = ref<SysOperLog[]>([])
const recentNotices = ref<SysNotice[]>([])

function formatLogTime(createTime: string) {
  const t = createTime.includes(' ') ? createTime.split(' ')[1] : createTime
  return t.slice(0, 8)
}

function componentStatus(name: string): 'UP' | 'DOWN' | undefined {
  return health.value?.components?.[name]?.status
}

const overallUp = computed(() => health.value?.status === 'UP')

/** 机架单元行：JVM/数据库/Redis/在线会话，数据驱动渲染，避免四份几乎相同的模板块。 */
const rackUnits = computed(() => {
  const dbUp = componentStatus('database') === 'UP'
  const redisUp = componentStatus('redis') === 'UP'
  return [
    {
      label: 'JVM',
      up: true,
      value: info.value ? formatUptime(info.value.uptimeMillis) : '—',
      meta: info.value ? `${info.value.threadCount} 线程 · 峰值 ${info.value.peakThreadCount}` : '加载中…',
    },
    { label: 'DATABASE', up: dbUp, value: dbUp ? '已连接' : '未连接', meta: 'web_admin · DB_0' },
    { label: 'REDIS', up: redisUp, value: redisUp ? '已连接' : '未连接', meta: 'node-0' },
    {
      label: '在线会话',
      up: !!onlineCount.value,
      value: `${onlineCount.value ?? '—'} 人`,
      meta: 'Redis 会话记录',
    },
  ]
})

function heapPercent(value: number) {
  return info.value?.jvmMaxMemory ? Math.min(100, (value / info.value.jvmMaxMemory) * 100) : 0
}

const heapUsedPercent = computed(() => (info.value ? heapPercent(info.value.jvmUsedMemory) : 0))
const heapAllocatedPercent = computed(() => (info.value ? heapPercent(info.value.jvmTotalMemory) : 0))

const heapTicks = computed(() => {
  const max = info.value?.jvmMaxMemory ?? 0
  return [0, 0.25, 0.5, 0.75, 1].map((ratio) => formatBytes(max * ratio))
})

const quickLinks = [
  { label: '用户管理', path: '/user', icon: 'User', perm: 'system:user:list' },
  { label: '角色管理', path: '/role', icon: 'UserFilled', perm: 'system:role:list' },
  { label: '菜单管理', path: '/menu', icon: 'Menu', perm: 'system:menu:list' },
  { label: '参数配置', path: '/config', icon: 'Setting', perm: 'system:config:list' },
  { label: '字典管理', path: '/dict', icon: 'Collection', perm: 'system:dict:list' },
  { label: '操作日志', path: '/log', icon: 'Tickets', perm: 'system:log:list' },
  { label: '公告管理', path: '/notice', icon: 'Bell', perm: 'business:notice:list' },
  { label: '在线用户', path: '/online', icon: 'Connection', perm: 'monitor:online:list' },
  { label: '服务器监控', path: '/server', icon: 'Monitor', perm: 'monitor:server:view' },
]

const visibleQuickLinks = computed(() => quickLinks.filter((link) => permissionStore.hasPermission(link.perm)))

async function loadAll() {
  const [infoResult, healthResult, onlineResult, logResult, noticeResult] = await Promise.allSettled([
    serverInfo(),
    healthStatus(),
    onlineUsers(),
    pageOperLogs({ pageNum: 1, pageSize: 8 }),
    pageNotices({ pageNum: 1, pageSize: 5 }),
  ])
  if (infoResult.status === 'fulfilled') info.value = infoResult.value
  if (healthResult.status === 'fulfilled') health.value = healthResult.value
  if (onlineResult.status === 'fulfilled') onlineCount.value = onlineResult.value.length
  if (logResult.status === 'fulfilled') recentLogs.value = logResult.value.records
  if (noticeResult.status === 'fulfilled') recentNotices.value = noticeResult.value.records
}

onMounted(loadAll)
</script>

<template>
  <div class="dashboard">
    <div class="status-rail">
      <div class="status-rail__left">
        <span class="status-dot" :class="overallUp ? 'is-up' : 'is-down'"></span>
        <span class="status-rail__title">{{ overallUp ? '系统运行中' : '系统异常' }}</span>
        <span class="status-rail__sep">·</span>
        <span class="status-rail__sub">web-framework / Django + Vue</span>
      </div>
      <div class="status-rail__right">
        <span class="status-rail__user">{{ authStore.userInfo?.nickname }}</span>
        <RackClock class="status-rail__clock" />
      </div>
    </div>

    <div class="rack-row">
      <div v-for="unit in rackUnits" :key="unit.label" class="rack-unit">
        <div class="rack-unit__head">
          <span class="status-dot" :class="unit.up ? 'is-up' : 'is-down'"></span>
          <span class="rack-unit__label">{{ unit.label }}</span>
        </div>
        <div class="rack-unit__value">{{ unit.value }}</div>
        <div class="rack-unit__meta">{{ unit.meta }}</div>
      </div>
    </div>

    <div class="mid-row">
      <div class="panel">
        <div class="panel__title">堆内存</div>
        <div class="meter" v-if="info">
          <div class="meter__track">
            <div class="meter__fill" :style="{ width: heapUsedPercent + '%' }"></div>
            <div class="meter__peak" :style="{ left: heapAllocatedPercent + '%' }"></div>
          </div>
          <div class="meter__ticks">
            <span v-for="tick in heapTicks" :key="tick" class="meter__tick">{{ tick }}</span>
          </div>
          <div class="meter__summary">
            已用 {{ formatBytes(info.jvmUsedMemory) }} / 已分配 {{ formatBytes(info.jvmTotalMemory) }} / 最大
            {{ formatBytes(info.jvmMaxMemory) }}
          </div>
        </div>
        <div v-else class="panel__empty">加载中…</div>
      </div>

      <div class="panel panel--dark">
        <div class="panel__title">操作日志</div>
        <div class="log-stream" v-if="recentLogs.length">
          <div v-for="log in recentLogs" :key="log.id" class="log-line">
            <span class="log-line__time">{{ formatLogTime(log.createTime) }}</span>
            <span class="log-line__title">{{ log.title }}</span>
            <span class="log-line__mark" :class="log.status === 1 ? 'is-up' : 'is-down'">
              {{ log.status === 1 ? '✓' : '✗' }}
            </span>
          </div>
        </div>
        <div v-else class="panel__empty">暂无操作记录</div>
      </div>
    </div>

    <div class="bottom-row">
      <div class="panel">
        <div class="panel__title">快捷入口</div>
        <div class="quick-links">
          <router-link v-for="link in visibleQuickLinks" :key="link.path" :to="link.path" class="quick-link">
            <el-icon class="quick-link__icon"><component :is="link.icon" /></el-icon>
            <span>{{ link.label }}</span>
          </router-link>
        </div>
      </div>

      <div class="panel">
        <div class="panel__title">最新公告</div>
        <div class="notice-list" v-if="recentNotices.length">
          <router-link v-for="notice in recentNotices" :key="notice.id" to="/notice" class="notice-item">
            <span class="notice-item__title">{{ notice.title }}</span>
            <span class="notice-item__date">{{ notice.createTime?.slice(0, 10) }}</span>
          </router-link>
        </div>
        <div v-else class="panel__empty">暂无公告</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 20px;
}

.status-rail {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--rack-rail);
  color: var(--rack-on-rail);
  padding: 14px 20px;
  border-radius: 10px;
}

.status-rail__left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.status-rail__title {
  font-weight: 600;
  font-size: 15px;
}

.status-rail__sep {
  color: var(--rack-on-rail-hairline);
}

.status-rail__sub {
  color: var(--rack-on-rail-muted);
  font-size: 13px;
}

.status-rail__right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.status-rail__user {
  font-size: 13px;
  color: var(--rack-on-rail-strong);
}

.status-rail__clock {
  font-family: var(--font-mono);
  font-size: 13px;
  color: var(--rack-signal-soft);
  letter-spacing: 0.02em;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
  flex-shrink: 0;
}

.status-dot.is-up {
  background: var(--rack-up);
  box-shadow: 0 0 0 3px var(--rack-up-glow);
}

.status-dot.is-down {
  background: var(--rack-down);
  box-shadow: 0 0 0 3px var(--rack-down-glow);
}

.rack-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.rack-unit {
  background: var(--rack-surface);
  border: 1px solid var(--rack-line);
  border-radius: 10px;
  padding: 16px;
}

.rack-unit__head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.rack-unit__label {
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--rack-ink-muted);
}

.rack-unit__value {
  font-family: var(--font-mono);
  font-size: 20px;
  font-weight: 500;
  color: var(--rack-ink);
}

.rack-unit__meta {
  margin-top: 4px;
  font-size: 12px;
  color: var(--rack-ink-muted);
}

.mid-row,
.bottom-row {
  display: grid;
  grid-template-columns: 1.3fr 1fr;
  gap: 16px;
}

.panel {
  background: var(--rack-surface);
  border: 1px solid var(--rack-line);
  border-radius: 10px;
  padding: 18px 20px;
}

.panel__title {
  font-size: 13px;
  font-weight: 600;
  color: var(--rack-ink-muted);
  letter-spacing: 0.04em;
  margin-bottom: 14px;
}

.panel__empty {
  color: var(--rack-ink-muted);
  font-size: 13px;
  padding: 20px 0;
  text-align: center;
}

.panel--dark {
  background: var(--rack-rail);
  border-color: var(--rack-rail);
}

.panel--dark .panel__title {
  color: var(--rack-on-rail-muted);
}

.panel--dark .panel__empty {
  color: var(--rack-on-rail-faint);
}

.meter__track {
  position: relative;
  height: 40px;
  background: var(--rack-bg);
  border: 1px solid var(--rack-line);
  border-radius: 6px;
  overflow: hidden;
}

.meter__fill {
  height: 100%;
  background: linear-gradient(90deg, var(--rack-signal-soft), var(--rack-signal));
  transition: width 0.6s ease;
}

.meter__peak {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--rack-ink);
  opacity: 0.55;
}

.meter__ticks {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--rack-ink-muted);
}

.meter__summary {
  margin-top: 12px;
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--rack-ink-muted);
}

.log-stream {
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 12px;
}

.log-line {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--rack-on-rail-strong);
}

.log-line__time {
  color: var(--rack-on-rail-faint);
  flex-shrink: 0;
}

.log-line__title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.log-line__mark.is-up {
  color: var(--rack-up);
}

.log-line__mark.is-down {
  color: var(--rack-down);
}

.quick-links {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.quick-link {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid var(--rack-line);
  border-radius: 8px;
  color: var(--rack-ink);
  text-decoration: none;
  font-size: 13px;
  transition: border-color 0.15s ease, color 0.15s ease;
}

.quick-link:hover {
  border-color: var(--rack-signal);
  color: var(--rack-signal);
}

.quick-link__icon {
  font-size: 15px;
  color: var(--rack-ink-muted);
}

.quick-link:hover .quick-link__icon {
  color: var(--rack-signal);
}

.notice-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.notice-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--rack-line);
  color: var(--rack-ink);
  text-decoration: none;
  font-size: 13px;
}

.notice-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.notice-item:hover .notice-item__title {
  color: var(--rack-signal);
}

.notice-item__date {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--rack-ink-muted);
  flex-shrink: 0;
  margin-left: 12px;
}

@media (max-width: 1200px) {
  .rack-row {
    grid-template-columns: repeat(2, 1fr);
  }
  .mid-row,
  .bottom-row {
    grid-template-columns: 1fr;
  }
  .quick-links {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .rack-row {
    grid-template-columns: 1fr;
  }
  .status-rail {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  .quick-links {
    grid-template-columns: 1fr;
  }
}

@media (prefers-reduced-motion: reduce) {
  .meter__fill {
    transition: none;
  }
}
</style>
