<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { createUser, pageUsers, removeUser, updateUser, type SysUser, type UserPageQuery } from '@/api/user'
import { listRoles, type SysRole } from '@/api/role'
import { usePagination } from '@/composables/usePagination'

const query = reactive<UserPageQuery>({ username: '', status: undefined })
const { loading, records, page, search, fetch } = usePagination<SysUser, UserPageQuery>(pageUsers, () => query)

const roles = ref<SysRole[]>([])

const dialogVisible = ref(false)
const dialogTitle = ref('新增用户')
const formRef = ref<FormInstance>()
const form = reactive<SysUser>({
  username: '',
  password: '',
  nickname: '',
  email: '',
  phone: '',
  status: 1,
  remark: '',
  roleIds: [],
})

const rules: FormRules = {
  username: [{ required: true, message: '请输入登录账号', trigger: 'blur' }],
  nickname: [{ required: true, message: '请输入昵称', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

function resetForm() {
  formRef.value?.resetFields()
  Object.assign(form, {
    id: undefined,
    username: '',
    password: '',
    nickname: '',
    email: '',
    phone: '',
    status: 1,
    remark: '',
    roleIds: [],
  })
}

function openCreate() {
  resetForm()
  rules.password = [{ required: true, message: '请输入密码', trigger: 'blur' }]
  dialogTitle.value = '新增用户'
  dialogVisible.value = true
}

function openEdit(row: SysUser) {
  resetForm()
  Object.assign(form, row, { password: '' })
  rules.password = []
  dialogTitle.value = '编辑用户'
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  const payload = { ...form }
  if (!payload.password) delete payload.password
  if (payload.id) {
    await updateUser(payload)
  } else {
    await createUser(payload)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  fetch()
}

async function handleRemove(row: SysUser) {
  await ElMessageBox.confirm(`确认删除用户「${row.username}」？`, '提示', { type: 'warning' })
  await removeUser(row.id!)
  ElMessage.success('删除成功')
  fetch()
}

async function handleStatusChange(row: SysUser) {
  await updateUser(row)
  ElMessage.success('状态已更新')
}

onMounted(async () => {
  roles.value = await listRoles()
  search()
})
</script>

<template>
  <div class="ws-page">
    <div class="ws-head">
      <div>
        <h2 class="ws-title">用户管理</h2>
        <p class="ws-sub">维护后台账号、角色绑定与账号启停状态，密码采用 BCrypt 加密存储。</p>
      </div>
      <div class="ws-head-actions">
        <el-button v-permission="'system:user:add'" type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          新增用户
        </el-button>
      </div>
    </div>

    <div class="ws-toolbar">
      <el-form :inline="true" :model="query" @submit.prevent="search">
        <el-form-item label="账号">
          <el-input v-model="query.username" placeholder="登录账号" clearable style="width: 200px" @keyup.enter="search">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="query.status" placeholder="全部" clearable style="width: 120px">
            <el-option label="启用" :value="1" />
            <el-option label="停用" :value="0" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button :loading="loading" @click="fetch">刷新</el-button>
        </el-form-item>
      </el-form>
      <div class="ws-toolbar__right">
        <span class="ws-mono">共 {{ page.total }} 个账号</span>
      </div>
    </div>

    <div class="ws-card ws-card--table">
      <el-table v-loading="loading" :data="records">
        <el-table-column label="用户" min-width="230">
          <template #default="{ row }">
            <div class="ws-entity">
              <span class="ws-tile ws-tile--avatar">{{ (row.username || 'U').slice(0, 1).toUpperCase() }}</span>
              <div class="ws-entity__text">
                <span class="ws-entity__title">{{ row.username }}</span>
                <span class="ws-entity__meta">{{ row.nickname || '未设置昵称' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="联系方式" min-width="200">
          <template #default="{ row }">
            <div class="ws-entity__text">
              <span class="ws-entity__title">{{ row.email || '—' }}</span>
              <span class="ws-entity__meta">{{ row.phone || '未填写手机号' }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-switch
              v-model="row.status"
              :active-value="1"
              :inactive-value="0"
              v-permission="'system:user:edit'"
              @change="handleStatusChange(row)"
            />
          </template>
        </el-table-column>

        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            <span class="ws-mono">{{ row.createTime }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button v-permission="'system:user:edit'" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-permission="'system:user:remove'" link type="danger" @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <div class="ws-empty">
            <span class="ws-empty__icon"><el-icon><User /></el-icon></span>
            <span>暂无用户数据</span>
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

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="580px" class="ws-dialog">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="ws-dialog-form">
        <div class="ws-form-grid">
          <el-form-item label="登录账号" prop="username">
            <el-input v-model="form.username" :disabled="!!form.id" placeholder="例如：zhangsan">
              <template #prefix><el-icon><User /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              show-password
              :placeholder="form.id ? '留空表示不修改' : '设置初始密码'"
            >
              <template #prefix><el-icon><Lock /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item label="昵称" prop="nickname">
            <el-input v-model="form.nickname" placeholder="展示名称" />
          </el-form-item>
          <el-form-item label="角色">
            <el-select v-model="form.roleIds" multiple placeholder="请选择角色" style="width: 100%">
              <el-option v-for="r in roles" :key="r.id" :label="r.roleName" :value="r.id!" />
            </el-select>
          </el-form-item>
          <el-form-item label="邮箱">
            <el-input v-model="form.email" placeholder="name@example.com">
              <template #prefix><el-icon><Message /></el-icon></template>
            </el-input>
          </el-form-item>
          <el-form-item label="手机号">
            <el-input v-model="form.phone" placeholder="联系电话">
              <template #prefix><el-icon><Iphone /></el-icon></template>
            </el-input>
          </el-form-item>
        </div>
        <div class="status-row">
          <div>
            <strong>账号状态</strong>
            <span>停用后该账号将无法登录后台</span>
          </div>
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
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
