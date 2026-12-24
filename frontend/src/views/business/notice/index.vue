<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules, type UploadRequestOptions } from 'element-plus'
import {
  createNotice,
  exportNotices,
  importNotices,
  type NoticePageQuery,
  pageNotices,
  removeNotice,
  type SysNotice,
  updateNotice,
} from '@/api/notice'
import { usePagination } from '@/composables/usePagination'
import { saveBlobAsFile } from '@/utils/download'

const query = reactive<NoticePageQuery>({ title: '', status: undefined })
const { loading, records, page, search, fetch } = usePagination<SysNotice, NoticePageQuery>(pageNotices, () => query)

const dialogVisible = ref(false)
const dialogTitle = ref('新增公告')
const formRef = ref<FormInstance>()
const form = reactive<SysNotice>({ title: '', content: '', noticeType: 1, status: 1 })

const rules: FormRules = {
  title: [{ required: true, message: '请输入公告标题', trigger: 'blur' }],
}

function resetForm() {
  formRef.value?.resetFields()
  Object.assign(form, { id: undefined, title: '', content: '', noticeType: 1, status: 1 })
}

function openCreate() {
  resetForm()
  dialogTitle.value = '新增公告'
  dialogVisible.value = true
}

function openEdit(row: SysNotice) {
  resetForm()
  Object.assign(form, row)
  dialogTitle.value = '编辑公告'
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  if (form.id) {
    await updateNotice(form)
  } else {
    await createNotice(form)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  fetch()
}

async function handleRemove(row: SysNotice) {
  await ElMessageBox.confirm(`确认删除公告「${row.title}」？`, '提示', { type: 'warning' })
  await removeNotice(row.id!)
  ElMessage.success('删除成功')
  fetch()
}

async function handleExport() {
  const blob = await exportNotices(query)
  saveBlobAsFile(blob, `公告列表_${Date.now()}.xlsx`)
}

async function handleImport(options: UploadRequestOptions) {
  const count = await importNotices(options.file)
  ElMessage.success(`导入成功，共 ${count} 条`)
  fetch()
  return count
}

function preview(content?: string) {
  if (!content) return '暂无内容'
  const text = content.replace(/\s+/g, ' ').trim()
  return text.length > 42 ? `${text.slice(0, 42)}…` : text
}

onMounted(search)
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">公告管理</h2>
        <p class="ws-sub">发布与管理站内通知、公告，支持 Excel 批量导入与按条件导出。</p>
      </div>
      <div class="ws-head-actions">
        <el-button v-permission="'business:notice:export'" @click="handleExport">
          <el-icon><Download /></el-icon>
          导出
        </el-button>
        <el-upload
          v-permission="'business:notice:import'"
          :show-file-list="false"
          :http-request="handleImport"
          accept=".xlsx,.xls"
          class="import-upload"
        >
          <el-button>
            <el-icon><Upload /></el-icon>
            导入
          </el-button>
        </el-upload>
        <el-button v-permission="'business:notice:add'" type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          新增公告
        </el-button>
      </div>
    </div>

    <div class="ws-toolbar">
      <el-form :inline="true" :model="query" @submit.prevent="search">
        <el-form-item label="标题">
          <el-input v-model="query.title" placeholder="公告标题" clearable style="width: 220px" @keyup.enter="search">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="query.status" placeholder="全部" clearable style="width: 120px">
            <el-option label="正常" :value="1" />
            <el-option label="关闭" :value="0" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="query.title = ''; query.status = undefined; search()">重置</el-button>
          <el-button :loading="loading" @click="fetch">刷新</el-button>
        </el-form-item>
      </el-form>
      <div class="ws-toolbar__right">
        <span class="ws-mono">共 {{ page.total }} 条公告</span>
      </div>
    </div>

    <div class="ws-card ws-card--table">
      <el-table v-loading="loading" :data="records">
        <el-table-column label="公告" min-width="320">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile ws-tile--amber"><el-icon><Bell /></el-icon></span>
              <div class="ws-entity__text">
                <span class="ws-entity__title">{{ row.title }}</span>
                <span class="ws-entity__meta">{{ preview(row.content) }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="类型" width="96" align="center">
          <template #default="{ row }">
            <span class="ws-pill" :class="row.noticeType === 1 ? 'ws-pill--blue' : 'ws-pill--purple'">
              {{ row.noticeType === 1 ? '通知' : '公告' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="96" align="center">
          <template #default="{ row }">
            <span class="ws-pill" :class="row.status === 1 ? 'ws-pill--green' : 'ws-pill--red'">
              <span class="ws-dot"></span>
              {{ row.status === 1 ? '正常' : '关闭' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="发布人" width="150">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile ws-tile--slate publisher-tile">{{ (row.createBy || '系').slice(0, 1).toUpperCase() }}</span>
              <span class="ws-entity__title">{{ row.createBy || '系统' }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            <span class="ws-mono">{{ row.createTime }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button v-permission="'business:notice:edit'" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-permission="'business:notice:remove'" link type="danger" @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <div class="ws-empty">
            <span class="ws-empty__icon"><el-icon><Bell /></el-icon></span>
            <span>暂无公告，点击右上角「新增公告」发布第一条公告</span>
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

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="ws-dialog-form">
        <el-form-item label="公告标题" prop="title">
          <el-input v-model="form.title" placeholder="输入公告标题" maxlength="128">
            <template #prefix><el-icon><Bell /></el-icon></template>
          </el-input>
        </el-form-item>

        <div class="notice-options">
          <div class="notice-option-group">
            <span class="notice-option-label">公告类型</span>
            <div class="type-picker">
              <button
                type="button"
                class="type-option"
                :class="{ 'is-active': form.noticeType === 1 }"
                @click="form.noticeType = 1"
              >
                <el-icon><Message /></el-icon>
                <div>
                  <strong>通知</strong>
                  <span>面向内部事项提醒</span>
                </div>
              </button>
              <button
                type="button"
                class="type-option"
                :class="{ 'is-active': form.noticeType === 2 }"
                @click="form.noticeType = 2"
              >
                <el-icon><Bell /></el-icon>
                <div>
                  <strong>公告</strong>
                  <span>面向全员正式公告</span>
                </div>
              </button>
            </div>
          </div>
          <div class="notice-option-group">
            <span class="notice-option-label">发布状态</span>
            <div class="status-row">
              <div>
                <strong>{{ form.status === 1 ? '正常展示' : '关闭归档' }}</strong>
                <span>{{ form.status === 1 ? '保存后立即可在列表查看' : '保存后不在正常列表中优先展示' }}</span>
              </div>
              <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
            </div>
          </div>
        </div>

        <el-form-item label="公告内容">
          <el-input v-model="form.content" type="textarea" :rows="7" placeholder="填写公告正文内容…" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.import-upload {
  display: inline-block;
}

.publisher-tile {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  font-size: 11px;
}

.notice-options {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 14px;
  margin-bottom: 14px;
}

.notice-option-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.notice-option-label {
  font-size: 12.5px;
  color: #4b5a6b;
}

.type-picker {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.type-option {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 9px 10px;
  border-radius: 11px;
  border: 1px solid var(--rack-line);
  background: #fff;
  cursor: pointer;
  font-family: inherit;
  text-align: left;
  transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
}

.type-option > .el-icon {
  font-size: 17px;
  color: #8b97a6;
  flex-shrink: 0;
}

.type-option strong {
  display: block;
  font-size: 12.5px;
  color: var(--rack-ink);
}

.type-option span {
  display: block;
  margin-top: 1px;
  font-size: 10.5px;
  color: #8a96a5;
}

.type-option:hover {
  border-color: #c4cfdb;
}

.type-option.is-active {
  border-color: var(--rack-signal);
  background: #fffbf5;
  box-shadow: 0 0 0 3px rgba(224, 147, 46, 0.12);
}

.type-option.is-active > .el-icon,
.type-option.is-active strong {
  color: #b26d12;
}

.status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 12px;
  border-radius: 11px;
  border: 1px solid #e5eaf0;
  background: #fafbfd;
  min-height: 34px;
}

.status-row strong {
  display: block;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--rack-ink);
}

.status-row span {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--rack-ink-muted);
  line-height: 1.4;
}

@media (max-width: 768px) {
  .notice-options {
    grid-template-columns: 1fr;
  }
}
</style>
