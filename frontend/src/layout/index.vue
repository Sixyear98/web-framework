<script setup lang="ts">
import { computed, ref, watch, type CSSProperties } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { usePermissionStore } from '@/store/permission'
import { useAuthStore } from '@/store/auth'
import { logout as logoutApi } from '@/api/auth'
import { setLocale, type SupportedLocale } from '@/i18n'
import Sidebar from './Sidebar.vue'

const COLLAPSED_KEY = 'web_sidebar_collapsed'
const WIDTH_KEY = 'web_sidebar_width'
const MIN_WIDTH = 200
const MAX_WIDTH = 420

const permissionStore = usePermissionStore()
const authStore = useAuthStore()
const router = useRouter()
const route = useRoute()
const { t, locale } = useI18n()

const collapsed = ref(readCollapsed())
const sidebarWidth = ref(readWidth())
const resizing = ref(false)

function readCollapsed(): boolean {
  try {
    return localStorage.getItem(COLLAPSED_KEY) === '1'
  } catch {
    return false
  }
}

function readWidth(): number {
  try {
    const raw = Number(localStorage.getItem(WIDTH_KEY))
    if (Number.isFinite(raw) && raw >= MIN_WIDTH && raw <= MAX_WIDTH) return raw
  } catch {
    /* ignore */
  }
  return 240
}

watch(collapsed, (value) => {
  try {
    localStorage.setItem(COLLAPSED_KEY, value ? '1' : '0')
  } catch {
    /* ignore */
  }
})

watch(sidebarWidth, (value) => {
  const clamped = Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, Math.round(value)))
  try {
    localStorage.setItem(WIDTH_KEY, String(clamped))
  } catch {
    /* ignore */
  }
})

const shellStyle = computed<CSSProperties>(
  () =>
    ({
      '--sidebar-width': collapsed.value ? '64px' : `${sidebarWidth.value}px`,
    }) as CSSProperties,
)

const pageTitle = computed(() => (route.meta.title as string | undefined) || '')

function handleLocaleChange(value: SupportedLocale) {
  setLocale(value)
}

async function handleLogout() {
  await ElMessageBox.confirm(t('common.confirmLogout'), t('common.tip'), { type: 'warning' })
  try {
    await logoutApi()
  } finally {
    authStore.clear()
    permissionStore.clear()
    router.push('/login')
  }
}
</script>

<template>
  <div
    class="app-shell"
    :class="{ 'is-collapsed': collapsed, 'is-resizing': resizing }"
    :style="shellStyle"
  >
    <Sidebar
      :menus="permissionStore.menuRoutes"
      :collapsed="collapsed"
      :width="sidebarWidth"
      @update:collapsed="collapsed = $event"
      @update:width="sidebarWidth = $event"
      @resizing="resizing = $event"
    />

    <div class="app-main">
      <header class="app-header">
        <div class="header-left">
          <div class="header-title">
            <span class="header-title__eyebrow">WEB ADMIN</span>
            <strong>{{ pageTitle || '控制台' }}</strong>
          </div>
        </div>

        <div class="header-right">
          <el-select v-model="locale" size="small" style="width: 110px" @change="handleLocaleChange">
            <el-option label="中文" value="zh-CN" />
            <el-option label="English" value="en-US" />
          </el-select>
          <div class="header-user">
            <span class="header-user__avatar">{{ (authStore.userInfo?.nickname || 'U').slice(0, 1) }}</span>
            <span class="nickname">{{ authStore.userInfo?.nickname }}</span>
          </div>
          <el-button link @click="handleLogout">{{ t('common.logout') }}</el-button>
        </div>
      </header>

      <main class="app-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  height: 100vh;
  overflow: hidden;
  background: var(--rack-bg);
}

.app-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100vh;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 60px;
  padding: 0 20px;
  flex-shrink: 0;
  background: rgba(255, 255, 255, 0.86);
  border-bottom: 1px solid var(--rack-line);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.header-title {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.header-title__eyebrow {
  font-family: var(--font-mono);
  font-size: 9.5px;
  letter-spacing: 0.14em;
  color: var(--rack-ink-muted);
}

.header-title strong {
  font-size: 15px;
  color: var(--rack-ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-user {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px 4px 4px;
  border-radius: 999px;
  background: var(--rack-bg);
  border: 1px solid transparent;
  transition: border-color 0.18s ease;
}

.header-user:hover {
  border-color: var(--rack-line);
}

.header-user__avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: linear-gradient(145deg, #f0b25c, #d9851f);
  color: #1c2531;
  font-size: 12px;
  font-weight: 700;
}

.nickname {
  font-size: 13px;
  color: var(--rack-ink);
}

.app-content {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

/* 拖动调整宽度时关闭宽度过渡，保证跟手 */
.app-shell.is-resizing :deep(.sidebar) {
  transition: none;
}

@media (max-width: 640px) {
  .header-title {
    display: none;
  }
  .nickname {
    display: none;
  }
}
</style>
