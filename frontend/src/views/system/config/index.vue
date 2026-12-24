<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import {
  createConfig,
  pageConfigs,
  removeConfig,
  updateConfig,
  type ConfigPageQuery,
  type SysConfig,
} from '@/api/config'
import { usePagination } from '@/composables/usePagination'

const query = reactive<ConfigPageQuery>({ configName: '' })
const { loading, records, page, search, fetch } = usePagination<SysConfig, ConfigPageQuery>(pageConfigs, () => query)

const dialogVisible = ref(false)
const dialogTitle = ref('新增参数')
const formRef = ref<FormInstance>()
const form = reactive<SysConfig>({ configName: '', configKey: '', configValue: '', remark: '' })

const rules: FormRules = {
  configName: [{ required: true, message: '请输入参数名称', trigger: 'blur' }],
  configKey: [{ required: true, message: '请输入参数键名', trigger: 'blur' }],
  configValue: [{ required: true, message: '请输入参数键值', trigger: 'blur' }],
}

function resetForm() {
  formRef.value?.resetFields()
  Object.assign(form, { id: undefined, configName: '', configKey: '', configValue: '', remark: '' })
}

function openCreate() {
  resetForm()
  dialogTitle.value = '新增参数'
  dialogVisible.value = true
}

function openEdit(row: SysConfig) {
  resetForm()
  Object.assign(form, row)
  dialogTitle.value = '编辑参数'
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  if (form.id) {
    await updateConfig(form)
  } else {
    await createConfig(form)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  fetch()
}

async function handleRemove(row: SysConfig) {
  await ElMessageBox.confirm(`确认删除参数「${row.configName}」？`, '提示', { type: 'warning' })
  await removeConfig(row.id!)
  ElMessage.success('删除成功')
  fetch()
}

onMounted(search)
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">参数配置</h2>
        <p class="ws-sub">维护全局 KV 参数，键名唯一；修改或删除后会同步刷新运行期参数缓存。</p>
      </div>
      <div class="ws-head-actions">
        <el-button v-permission="'system:config:add'" type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          新增参数
        </el-button>
      </div>
    </div>

    <div class="ws-toolbar">
      <el-form :inline="true" :model="query" @submit.prevent="search">
        <el-form-item label="参数名称">
          <el-input v-model="query.configName" placeholder="搜索参数名称" clearable style="width: 220px" @keyup.enter="search">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button :loading="loading" @click="fetch">刷新</el-button>
        </el-form-item>
      </el-form>
      <div class="ws-toolbar__right">
        <span class="ws-mono">共 {{ page.total }} 项参数</span>
      </div>
    </div>

    <div class="ws-card ws-card--table">
      <el-table v-loading="loading" :data="records">
        <el-table-column label="参数名称" min-width="200">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile ws-tile--amber"><el-icon><Setting /></el-icon></span>
              <div class="ws-entity__text">
                <span class="ws-entity__title">{{ row.configName }}</span>
                <span class="ws-entity__meta">{{ row.remark || '暂无备注' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="参数键名" min-width="190">
          <template #default="{ row }">
            <code class="ws-code">{{ row.configKey }}</code>
          </template>
        </el-table-column>

        <el-table-column label="参数键值" min-width="220">
          <template #default="{ row }">
            <code class="ws-code">{{ row.configValue }}</code>
          </template>
        </el-table-column>

        <el-table-column label="更新时间" width="180">
          <template #default="{ row }">
            <span class="ws-mono">{{ row.updateTime }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button v-permission="'system:config:edit'" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-permission="'system:config:remove'" link type="danger" @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <div class="ws-empty">
            <span class="ws-empty__icon"><el-icon><Setting /></el-icon></span>
            <span>暂无参数配置</span>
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
          <el-form-item label="参数名称" prop="configName">
            <el-input v-model="form.configName" placeholder="例如：文件上传大小限制" />
          </el-form-item>
          <el-form-item label="参数键名" prop="configKey">
            <el-input v-model="form.configKey" :disabled="!!form.id" placeholder="例如：upload.maxSize">
              <template #prefix><el-icon><Key /></el-icon></template>
            </el-input>
          </el-form-item>
        </div>
        <el-form-item label="参数键值" prop="configValue">
          <el-input v-model="form.configValue" placeholder="参数取值" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="说明该参数的用途" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
