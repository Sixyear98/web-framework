<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import {
  createDictType,
  pageDictTypes,
  removeDictType,
  updateDictType,
  type DictTypePageQuery,
  type SysDictType,
} from '@/api/dict'
import { usePagination } from '@/composables/usePagination'

const router = useRouter()
const query = reactive<DictTypePageQuery>({ dictName: '' })
const { loading, records, page, search, fetch } = usePagination<SysDictType, DictTypePageQuery>(
  pageDictTypes,
  () => query,
)

const dialogVisible = ref(false)
const dialogTitle = ref('新增字典类型')
const formRef = ref<FormInstance>()
const form = reactive<SysDictType>({ dictName: '', dictType: '', status: 1, remark: '' })

const rules: FormRules = {
  dictName: [{ required: true, message: '请输入字典名称', trigger: 'blur' }],
  dictType: [{ required: true, message: '请输入字典类型编码', trigger: 'blur' }],
}

function resetForm() {
  formRef.value?.resetFields()
  Object.assign(form, { id: undefined, dictName: '', dictType: '', status: 1, remark: '' })
}

function openCreate() {
  resetForm()
  dialogTitle.value = '新增字典类型'
  dialogVisible.value = true
}

function openEdit(row: SysDictType) {
  resetForm()
  Object.assign(form, row)
  dialogTitle.value = '编辑字典类型'
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  if (form.id) {
    await updateDictType(form)
  } else {
    await createDictType(form)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  fetch()
}

async function handleRemove(row: SysDictType) {
  await ElMessageBox.confirm(`确认删除字典类型「${row.dictName}」？`, '提示', { type: 'warning' })
  await removeDictType(row.id!)
  ElMessage.success('删除成功')
  fetch()
}

function goData(row: SysDictType) {
  router.push({ path: '/dict/data', query: { dictType: row.dictType } })
}

onMounted(search)
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">字典管理</h2>
        <p class="ws-sub">维护字典类型与字典项，为下拉选项、状态枚举提供统一数据源。</p>
      </div>
      <div class="ws-head-actions">
        <el-button v-permission="'system:dict:add'" type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          新增字典类型
        </el-button>
      </div>
    </div>

    <div class="ws-toolbar">
      <el-form :inline="true" :model="query" @submit.prevent="search">
        <el-form-item label="字典名称">
          <el-input v-model="query.dictName" placeholder="搜索字典名称" clearable style="width: 220px" @keyup.enter="search">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button :loading="loading" @click="fetch">刷新</el-button>
        </el-form-item>
      </el-form>
      <div class="ws-toolbar__right">
        <span class="ws-mono">共 {{ page.total }} 个字典类型</span>
      </div>
    </div>

    <div class="ws-card ws-card--table">
      <el-table v-loading="loading" :data="records">
        <el-table-column label="字典类型" min-width="240">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile ws-tile--blue"><el-icon><Collection /></el-icon></span>
              <div class="ws-entity__text">
                <span class="ws-entity__title">{{ row.dictName }}</span>
                <span class="ws-entity__meta">{{ row.remark || '暂无备注' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="类型编码" min-width="190">
          <template #default="{ row }">
            <code class="ws-code">{{ row.dictType }}</code>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <span class="ws-pill" :class="row.status === 1 ? 'ws-pill--green' : 'ws-pill--red'">
              <span class="ws-dot"></span>
              {{ row.status === 1 ? '启用' : '停用' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="更新时间" width="180">
          <template #default="{ row }">
            <span class="ws-mono">{{ row.updateTime }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="goData(row)">
              字典数据
              <el-icon class="el-icon--right"><ArrowRight /></el-icon>
            </el-button>
            <el-button v-permission="'system:dict:edit'" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-permission="'system:dict:remove'" link type="danger" @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <div class="ws-empty">
            <span class="ws-empty__icon"><el-icon><Collection /></el-icon></span>
            <span>暂无字典类型</span>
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

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="ws-dialog-form">
        <div class="ws-form-grid">
          <el-form-item label="字典名称" prop="dictName">
            <el-input v-model="form.dictName" placeholder="例如：用户状态" />
          </el-form-item>
          <el-form-item label="字典类型编码" prop="dictType">
            <el-input v-model="form.dictType" :disabled="!!form.id" placeholder="例如：sys_user_status">
              <template #prefix><el-icon><Key /></el-icon></template>
            </el-input>
          </el-form-item>
        </div>
        <div class="status-row">
          <div>
            <strong>启用状态</strong>
            <span>停用后该字典类型不再对外提供选项</span>
          </div>
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
        </div>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="选填" />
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
.status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 13px;
  margin-bottom: 14px;
  border-radius: 11px;
  border: 1px solid #e5eaf0;
  background: #fafbfd;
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
  font-size: 11px;
  color: var(--rack-ink-muted);
}
</style>
