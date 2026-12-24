<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { forceLogout, onlineUsers } from '@/api/monitor'

const loading = ref(false)
const users = ref<string[]>([])

async function load() {
  loading.value = true
  try {
    users.value = await onlineUsers()
  } finally {
    loading.value = false
  }
}

async function handleForceLogout(userId: string) {
  await ElMessageBox.confirm(`确认强制下线用户「${userId}」？`, '提示', { type: 'warning' })
  await forceLogout(userId)
  ElMessage.success('已强制下线')
  load()
}

onMounted(load)
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">在线用户</h2>
        <p class="ws-sub">查看 Redis 中当前活跃的登录会话，可对指定会话执行强制下线操作。</p>
      </div>
      <div class="ws-head-actions">
        <el-button :loading="loading" @click="load">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div class="online-layout">
      <div class="ws-card online-summary">
        <div class="online-summary__icon">
          <el-icon><Connection /></el-icon>
        </div>
        <div>
          <span class="online-summary__label">当前在线会话</span>
          <strong class="online-summary__num">{{ users.length }}</strong>
          <span class="online-summary__meta">Redis 节点 web/0 · 会话有效期 2 小时</span>
        </div>
      </div>

      <div class="ws-card ws-card--table online-table">
        <el-table v-loading="loading" :data="users.map((userId) => ({ userId }))">
          <el-table-column label="会话用户" min-width="260">
            <template #default="{ row }">
              <div class="ws-entity">
                <span class="ws-tile ws-tile--blue"><el-icon><User /></el-icon></span>
                <div class="ws-entity__text">
                  <span class="ws-entity__title">用户 #{{ row.userId }}</span>
                  <span class="ws-entity__meta">已通过 JWT 身份验证的活跃会话</span>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="会话标识" min-width="220">
            <template #default="{ row }">
              <code class="ws-code">web:online:{{ row.userId }}</code>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="100" align="center">
            <template #default>
              <span class="ws-pill ws-pill--green">
                <span class="ws-dot"></span>
                在线
              </span>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="150" fixed="right">
            <template #default="{ row }">
              <el-button
                v-permission="'monitor:online:forceLogout'"
                link
                type="danger"
                @click="handleForceLogout(row.userId)"
              >
                强制下线
              </el-button>
            </template>
          </el-table-column>
          <template #empty>
            <div class="ws-empty">
              <span class="ws-empty__icon"><el-icon><Connection /></el-icon></span>
              <span>当前没有在线会话</span>
            </div>
          </template>
        </el-table>
      </div>
    </div>

    <div class="ws-note-strip">
      <el-icon><InfoFilled /></el-icon>
      <span>强制下线会清除 Redis 中的会话记录；已签发的 JWT 在到期前仍可通过签名校验，如需立即失效请使用登出黑名单机制。</span>
    </div>
  </div>
</template>

<style scoped>
.online-layout {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.online-summary {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 20px;
  background:
    radial-gradient(120% 90% at 0% 0%, rgba(224, 147, 46, 0.12), transparent 55%),
    var(--rack-surface);
}

.online-summary__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  border-radius: 13px;
  background: linear-gradient(145deg, #233043, #16202c);
  color: #f4c27a;
  font-size: 20px;
  flex-shrink: 0;
}

.online-summary__label {
  display: block;
  font-size: 12px;
  color: var(--rack-ink-muted);
}

.online-summary__num {
  display: block;
  margin: 4px 0 3px;
  font-family: var(--font-mono);
  font-size: 30px;
  font-weight: 600;
  line-height: 1.1;
  color: var(--rack-ink);
}

.online-summary__meta {
  display: block;
  font-size: 11.5px;
  color: #8a96a5;
  line-height: 1.6;
}

.online-table {
  min-width: 0;
}

@media (max-width: 1024px) {
  .online-layout {
    grid-template-columns: 1fr;
  }
}
</style>
