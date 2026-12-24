<script setup lang="ts">
import { onMounted, reactive } from 'vue'
import { type LogPageQuery, pageOperLogs, type SysOperLog } from '@/api/log'
import { usePagination } from '@/composables/usePagination'

const query = reactive<LogPageQuery>({ title: '', status: undefined })
const { loading, records, page, search, fetch } = usePagination<SysOperLog, LogPageQuery>(pageOperLogs, () => query)

const BIZ_TYPE_META: Record<string, { label: string; tone: string }> = {
  INSERT: { label: '新增', tone: 'green' },
  UPDATE: { label: '修改', tone: 'blue' },
  DELETE: { label: '删除', tone: 'red' },
  EXPORT: { label: '导出', tone: 'amber' },
  IMPORT: { label: '导入', tone: 'purple' },
  RELEASE: { label: '发布', tone: 'amber' },
  OTHER: { label: '其他', tone: 'gray' },
}

function bizTypeMeta(type?: string) {
  return BIZ_TYPE_META[type || 'OTHER'] || { label: type || '其他', tone: 'gray' }
}

function methodClass(method?: string) {
  return `method--${(method || 'get').toLowerCase()}`
}

onMounted(search)
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">操作日志</h2>
        <p class="ws-sub">自动记录后台写操作的模块、操作人、请求地址与耗时，展开行可查看参数与错误信息。</p>
      </div>
      <div class="ws-head-actions">
        <el-button :loading="loading" @click="fetch">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div class="ws-toolbar">
      <el-form :inline="true" :model="query" @submit.prevent="search">
        <el-form-item label="操作模块">
          <el-input v-model="query.title" placeholder="搜索操作模块" clearable style="width: 200px" @keyup.enter="search">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="query.status" placeholder="全部" clearable style="width: 120px">
            <el-option label="成功" :value="1" />
            <el-option label="失败" :value="0" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="query.title = ''; query.status = undefined; search()">重置</el-button>
        </el-form-item>
      </el-form>
      <div class="ws-toolbar__right">
        <span class="ws-mono">共 {{ page.total }} 条日志</span>
      </div>
    </div>

    <div class="ws-card ws-card--table">
      <el-table v-loading="loading" :data="records">
        <el-table-column type="expand" width="42">
          <template #default="{ row }">
            <div class="log-detail">
              <div class="log-detail__item log-detail__item--wide">
                <span class="log-detail__label">方法</span>
                <pre class="log-detail__code">{{ row.method }}</pre>
              </div>
              <div class="log-detail__item">
                <span class="log-detail__label">请求参数</span>
                <pre class="log-detail__code">{{ row.params || '无' }}</pre>
              </div>
              <div v-if="row.errorMsg" class="log-detail__item log-detail__item--wide">
                <span class="log-detail__label">错误信息</span>
                <pre class="log-detail__code log-detail__code--error">{{ row.errorMsg }}</pre>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="操作模块" min-width="160">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile" :class="row.status === 1 ? 'ws-tile--amber' : 'ws-tile--red'">
                <el-icon><Tickets /></el-icon>
              </span>
              <div class="ws-entity__text">
                <span class="ws-entity__title">{{ row.title }}</span>
                <span class="ws-entity__meta">{{ bizTypeMeta(row.businessType).label }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="业务类型" width="96" align="center">
          <template #default="{ row }">
            <span class="ws-pill" :class="`ws-pill--${bizTypeMeta(row.businessType).tone}`">
              {{ bizTypeMeta(row.businessType).label }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="请求" min-width="260">
          <template #default="{ row }">
            <div class="request-cell">
              <span class="method-badge" :class="methodClass(row.requestMethod)">{{ row.requestMethod }}</span>
              <code class="ws-code request-uri">{{ row.requestUri }}</code>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="操作人" min-width="150">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile ws-tile--slate operator-tile">{{ (row.operatorName || '?').slice(0, 1).toUpperCase() }}</span>
              <div class="ws-entity__text">
                <span class="ws-entity__title">{{ row.operatorName || '未知' }}</span>
                <span class="ws-entity__meta">{{ row.operatorIp || '—' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="92" align="center">
          <template #default="{ row }">
            <span class="ws-pill" :class="row.status === 1 ? 'ws-pill--green' : 'ws-pill--red'">
              <span class="ws-dot"></span>
              {{ row.status === 1 ? '成功' : '失败' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="耗时" width="100" align="right">
          <template #default="{ row }">
            <span class="cost" :class="{ 'cost--slow': row.costMs >= 500 }">{{ row.costMs }} ms</span>
          </template>
        </el-table-column>

        <el-table-column label="操作时间" width="175">
          <template #default="{ row }">
            <span class="ws-mono">{{ row.createTime }}</span>
          </template>
        </el-table-column>

        <template #empty>
          <div class="ws-empty">
            <span class="ws-empty__icon"><el-icon><Tickets /></el-icon></span>
            <span>暂无操作日志</span>
          </div>
        </template>
      </el-table>
      <div class="ws-pager">
        <el-pagination
          v-model:current-page="page.pageNum"
          v-model:page-size="page.pageSize"
          :total="page.total"
          layout="total, prev, pager, next, sizes"
          @current-change="fetch"
          @size-change="search"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.request-cell {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.request-uri {
  flex: 1;
  min-width: 0;
  background: transparent;
  border-color: transparent;
  padding-left: 2px;
  color: #445366;
}

.method-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 48px;
  padding: 3px 7px;
  border-radius: 7px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.04em;
  background: #f1f4f8;
  color: #566476;
  flex-shrink: 0;
}

.method--get { background: #eaf7f1; color: #237a56; }
.method--post { background: #eef5fd; color: #2766a8; }
.method--put { background: #fff6e8; color: #b26d12; }
.method--delete { background: #fdf0ef; color: #c2413a; }

.operator-tile {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  font-size: 12px;
}

.cost {
  font-family: var(--font-mono);
  font-size: 12px;
  color: #526174;
}

.cost--slow {
  color: #c2413a;
}

.log-detail {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 18px;
  padding: 12px 18px 12px 54px;
  background: #fafbfd;
}

.log-detail__item {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.log-detail__item--wide {
  grid-column: 1 / -1;
}

.log-detail__label {
  font-size: 11px;
  color: #8a96a5;
}

.log-detail__code {
  margin: 0;
  padding: 9px 11px;
  border-radius: 9px;
  background: #fff;
  border: 1px solid #e6ebf1;
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.6;
  color: #445366;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 180px;
  overflow: auto;
}

.log-detail__code--error {
  border-color: #f3cdc9;
  background: #fffafa;
  color: #b93a33;
}

@media (max-width: 768px) {
  .log-detail {
    grid-template-columns: 1fr;
    padding-left: 18px;
  }
}
</style>
