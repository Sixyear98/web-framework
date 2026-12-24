<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import {
  createDictData,
  pageDictData,
  removeDictData,
  updateDictData,
  type DictDataPageQuery,
  type SysDictData,
} from '@/api/dict'
import { usePagination } from '@/composables/usePagination'

const route = useRoute()
const query = reactive<DictDataPageQuery>({ dictType: (route.query.dictType as string) || '' })
const { loading, records, page, search, fetch } = usePagination<SysDictData, DictDataPageQuery>(
  pageDictData,
  () => query,
)

const dialogVisible = ref(false)
const dialogTitle = ref('新增字典数据')
const formRef = ref<FormInstance>()
const form = reactive<SysDictData>({
  dictType: query.dictType || '',
  dictLabel: '',
  dictValue: '',
  sort: 0,
  status: 1,
})

const rules: FormRules = {
  dictType: [{ required: true, message: '请输入字典类型编码', trigger: 'blur' }],
  dictLabel: [{ required: true, message: '请输入数据标签', trigger: 'blur' }],
  dictValue: [{ required: true, message: '请输入数据键值', trigger: 'blur' }],
}

function resetForm() {
  formRef.value?.resetFields()
  Object.assign(form, {
    id: undefined,
    dictType: query.dictType || '',
    dictLabel: '',
    dictValue: '',
    sort: 0,
    status: 1,
  })
}

function openCreate() {
  resetForm()
  dialogTitle.value = '新增字典数据'
  dialogVisible.value = true
}

function openEdit(row: SysDictData) {
  resetForm()
  Object.assign(form, row)
  dialogTitle.value = '编辑字典数据'
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  if (form.id) {
    await updateDictData(form)
  } else {
    await createDictData(form)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  fetch()
}

async function handleRemove(row: SysDictData) {
  await ElMessageBox.confirm(`确认删除字典数据「${row.dictLabel}」？`, '提示', { type: 'warning' })
  await removeDictData(row.id!)
  ElMessage.success('删除成功')
  fetch()
}

onMounted(search)
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">字典数据</h2>
        <p class="ws-sub">维护某个字典类型下的具体选项，按排序号升序返回给前端下拉组件。</p>
      </div>
      <div class="ws-head-actions">
        <el-button v-permission="'system:dict:add'" type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          新增字典数据
        </el-button>
      </div>
    </div>

    <div class="ws-toolbar">
      <el-form :inline="true" :model="query" @submit.prevent="search">
        <el-form-item label="字典类型">
          <el-input
            v-model="query.dictType"
            placeholder="字典类型编码"
            clearable
            style="width: 220px"
            @keyup.enter="search"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button :loading="loading" @click="fetch">刷新</el-button>
        </el-form-item>
      </el-form>
      <div class="ws-toolbar__right">
        <span v-if="query.dictType" class="ws-pill ws-pill--blue">
          <el-icon><Collection /></el-icon>
          {{ query.dictType }}
        </span>
        <span class="ws-mono">共 {{ page.total }} 条数据</span>
      </div>
    </div>

    <div class="ws-card ws-card--table">
      <el-table v-loading="loading" :data="records">
        <el-table-column label="数据标签" min-width="220">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile ws-tile--green"><el-icon><Tag /></el-icon></span>
              <div class="ws-entity__text">
                <span class="ws-entity__title">{{ row.dictLabel }}</span>
                <span class="ws-entity__meta">{{ row.remark || '暂无备注' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="数据键值" min-width="140">
          <template #default="{ row }">
            <code class="ws-code">{{ row.dictValue }}</code>
          </template>
        </el-table-column>

        <el-table-column label="所属类型" min-width="170">
          <template #default="{ row }">
            <code class="ws-code">{{ row.dictType }}</code>
          </template>
        </el-table-column>

        <el-table-column label="排序" width="84" align="center">
          <template #default="{ row }">
            <span class="sort-badge">{{ row.sort }}</span>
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

        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            <span class="ws-mono">{{ row.createTime }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button v-permission="'system:dict:edit'" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-permission="'system:dict:remove'" link type="danger" @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <div class="ws-empty">
            <span class="ws-empty__icon"><el-icon><Tag /></el-icon></span>
            <span>暂无字典数据</span>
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

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="540px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="ws-dialog-form">
        <el-form-item label="字典类型" prop="dictType">
          <el-input v-model="form.dictType" placeholder="例如：sys_user_status">
            <template #prefix><el-icon><Collection /></el-icon></template>
          </el-input>
        </el-form-item>
        <div class="ws-form-grid">
          <el-form-item label="数据标签" prop="dictLabel">
            <el-input v-model="form.dictLabel" placeholder="展示文案" />
          </el-form-item>
          <el-form-item label="数据键值" prop="dictValue">
            <el-input v-model="form.dictValue" placeholder="存储值" />
          </el-form-item>
          <el-form-item label="排序号">
            <el-input-number v-model="form.sort" :min="0" controls-position="right" style="width: 100%" />
          </el-form-item>
          <el-form-item label="状态">
            <div class="status-inline">
              <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
              <span>{{ form.status === 1 ? '启用' : '停用' }}</span>
            </div>
          </el-form-item>
        </div>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="选填" />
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
.sort-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 24px;
  padding: 0 6px;
  border-radius: 7px;
  background: #f3f5f8;
  font-family: var(--font-mono);
  font-size: 12px;
  color: #5b6878;
}

.status-inline {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  font-size: 13px;
  color: #4b5a6b;
}
</style>
