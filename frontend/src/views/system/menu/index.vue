<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { createMenu, menuTree, removeMenu, updateMenu, type SysMenu } from '@/api/menu'
import { usePermissionStore } from '@/store/permission'
import { resolveMenuIcon } from '@/layout/menu'

interface TreeNode extends SysMenu {
  children?: TreeNode[]
}

const permissionStore = usePermissionStore()
const loading = ref(false)
const allMenus = ref<TreeNode[]>([])
const keyword = ref('')
const typeFilter = ref<number | ''>('')
const tableRef = ref<{ toggleRowExpansion: (row: SysMenu, expanded: boolean) => void } | null>(null)

const canEdit = computed(() => permissionStore.hasPermission('system:menu:edit'))

const TYPE_META: Record<number, { label: string; tone: string }> = {
  1: { label: '目录', tone: 'dir' },
  2: { label: '菜单', tone: 'menu' },
  3: { label: '按钮', tone: 'btn' },
}

const ICON_OPTIONS = [
  'Setting', 'User', 'UserFilled', 'Menu', 'Tools', 'Collection', 'Tickets', 'Briefcase',
  'Bell', 'Monitor', 'Connection', 'Cpu', 'Odometer', 'Grid', 'Document', 'Folder', 'List',
  'Lock', 'Key', 'Star', 'DataLine', 'Histogram', 'Operation', 'ChatDotRound',
]

const flatMenus = computed(() => {
  const result: TreeNode[] = []
  const walk = (nodes: TreeNode[]) => {
    for (const node of nodes) {
      result.push(node)
      if (node.children?.length) walk(node.children)
    }
  }
  walk(allMenus.value)
  return result
})

const stats = computed(() => {
  const list = flatMenus.value
  return {
    total: list.length,
    dir: list.filter((m) => m.menuType === 1).length,
    menu: list.filter((m) => m.menuType === 2).length,
    button: list.filter((m) => m.menuType === 3).length,
    enabled: list.filter((m) => m.status === 1).length,
  }
})

function matchesFilter(node: TreeNode, kw: string, type: number | '') {
  const typeOk = type === '' || node.menuType === type
  if (!typeOk) return false
  if (!kw) return true
  return [node.menuName, node.path, node.component, node.perms]
    .some((value) => (value || '').toLowerCase().includes(kw))
}

function filterTree(nodes: TreeNode[], kw: string, type: number | ''): TreeNode[] {
  if (!kw && type === '') return nodes
  const result: TreeNode[] = []
  for (const node of nodes) {
    const children = node.children || []
    if (matchesFilter(node, kw, type)) {
      result.push({ ...node, children: filterTree(children, '', type) })
      continue
    }
    const keptChildren = filterTree(children, kw, type)
    if (keptChildren.length) {
      result.push({ ...node, children: keptChildren })
    }
  }
  return result
}

const filteredMenus = computed(() => filterTree(allMenus.value, keyword.value.trim().toLowerCase(), typeFilter.value))

function menuIcon(row: SysMenu): string {
  if (row.menuType === 3) return 'Operation'
  return resolveMenuIcon(row.icon)
}

function expandFiltered(expanded: boolean) {
  nextTick(() => {
    const table = tableRef.value
    if (!table) return
    const walk = (nodes: TreeNode[]) => {
      for (const node of nodes) {
        table.toggleRowExpansion(node, expanded)
        if (node.children?.length) walk(node.children)
      }
    }
    walk(filteredMenus.value)
  })
}

/* ------------------------------ 表单 ------------------------------ */
const dialogVisible = ref(false)
const dialogTitle = ref('新增菜单')
const formRef = ref<FormInstance>()
const form = reactive<SysMenu>({
  parentId: 0,
  menuName: '',
  menuType: 1,
  path: '',
  component: '',
  icon: '',
  perms: '',
  sort: 0,
  visible: 1,
  status: 1,
})

const rules: FormRules = {
  menuName: [{ required: true, message: '请输入菜单名称', trigger: 'blur' }],
  sort: [{ required: true, message: '请输入排序号', trigger: 'blur' }],
}

const parentName = computed(() => {
  if (!form.parentId) return '根目录'
  return flatMenus.value.find((m) => m.id === form.parentId)?.menuName || `ID ${form.parentId}`
})

function resetForm(parentId = 0) {
  formRef.value?.resetFields()
  Object.assign(form, {
    id: undefined,
    parentId,
    menuName: '',
    menuType: 1,
    path: '',
    component: '',
    icon: '',
    perms: '',
    sort: 0,
    visible: 1,
    status: 1,
  })
}

function openCreate(parentId = 0) {
  resetForm(parentId)
  dialogTitle.value = parentId ? '新增子项' : '新增根菜单'
  dialogVisible.value = true
}

function openEdit(row: SysMenu) {
  resetForm(row.parentId || 0)
  Object.assign(form, {
    ...row,
    children: undefined,
  })
  dialogTitle.value = '编辑菜单'
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  const payload: SysMenu = { ...form }
  delete (payload as { children?: unknown }).children
  if (payload.id) {
    await updateMenu(payload)
  } else {
    await createMenu(payload)
  }
  ElMessage.success('保存成功')
  dialogVisible.value = false
  await load()
}

async function handleRemove(row: SysMenu) {
  await ElMessageBox.confirm(`确认删除菜单「${row.menuName}」？子菜单需先删除。`, '提示', { type: 'warning' })
  await removeMenu(row.id!)
  ElMessage.success('删除成功')
  await load()
}

async function handleStatusChange(row: SysMenu, value: number) {
  const previous = value === 1 ? 0 : 1
  try {
    await updateMenu({ id: row.id, status: value } as SysMenu)
    ElMessage.success(value === 1 ? '已启用' : '已停用')
  } catch {
    row.status = previous
  }
}

async function load() {
  loading.value = true
  try {
    allMenus.value = (await menuTree()) as TreeNode[]
    expandFiltered(true)
  } finally {
    loading.value = false
  }
}

function handleFilterChange() {
  expandFiltered(true)
}

onMounted(load)
</script>

<template>
  <div class="menu-page">
    <div class="page-head">
      <div>
        <h2 class="page-title">菜单管理</h2>
        <p class="page-sub">维护目录、菜单与按钮权限点，控制侧边栏结构与接口权限标识。</p>
      </div>
      <div class="head-stats">
        <div class="stat-chip">
          <span class="stat-chip__num">{{ stats.total }}</span>
          <span class="stat-chip__label">全部节点</span>
        </div>
        <div class="stat-chip">
          <span class="stat-chip__num">{{ stats.dir }}</span>
          <span class="stat-chip__label">目录</span>
        </div>
        <div class="stat-chip">
          <span class="stat-chip__num">{{ stats.menu }}</span>
          <span class="stat-chip__label">菜单</span>
        </div>
        <div class="stat-chip">
          <span class="stat-chip__num">{{ stats.button }}</span>
          <span class="stat-chip__label">按钮</span>
        </div>
        <div class="stat-chip stat-chip--ok">
          <span class="stat-chip__num">{{ stats.enabled }}</span>
          <span class="stat-chip__label">已启用</span>
        </div>
      </div>
    </div>

    <div class="toolbar">
      <div class="toolbar__filters">
        <el-input
          v-model="keyword"
          class="search-input"
          placeholder="搜索菜单名称 / 路由 / 权限标识"
          clearable
          @input="handleFilterChange"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="typeFilter" class="type-select" placeholder="全部类型" clearable @change="handleFilterChange">
          <el-option label="目录" :value="1" />
          <el-option label="菜单" :value="2" />
          <el-option label="按钮" :value="3" />
        </el-select>
      </div>
      <div class="toolbar__actions">
        <el-button @click="expandFiltered(true)">展开全部</el-button>
        <el-button @click="expandFiltered(false)">收起全部</el-button>
        <el-button :loading="loading" @click="load">刷新</el-button>
        <el-button v-permission="'system:menu:add'" type="primary" @click="openCreate(0)">
          <el-icon><Plus /></el-icon>
          新增根菜单
        </el-button>
      </div>
    </div>

    <div class="table-shell">
      <el-table
        ref="tableRef"
        v-loading="loading"
        :data="filteredMenus"
        row-key="id"
        default-expand-all
        :tree-props="{ children: 'children' }"
        border
      >
        <el-table-column label="菜单名称" min-width="240">
          <template #default="{ row }">
            <div class="name-cell">
              <span class="icon-tile" :class="`tone-${TYPE_META[row.menuType]?.tone || 'dir'}`">
                <el-icon><component :is="menuIcon(row)" /></el-icon>
              </span>
              <div class="name-cell__text">
                <span class="name-cell__title">{{ row.menuName }}</span>
                <span v-if="row.children?.length" class="name-cell__meta">{{ row.children.length }} 个子项</span>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="类型" width="92" align="center">
          <template #default="{ row }">
            <span class="type-pill" :class="`type-pill--${TYPE_META[row.menuType]?.tone || 'dir'}`">
              {{ TYPE_META[row.menuType]?.label || '未知' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="路由 / 组件" min-width="230">
          <template #default="{ row }">
            <div v-if="row.path || row.component" class="route-cell">
              <code v-if="row.path" class="code-text code-text--strong">{{ row.path }}</code>
              <span v-if="row.component" class="route-cell__component">{{ row.component }}</span>
            </div>
            <span v-else class="empty-dash">—</span>
          </template>
        </el-table-column>

        <el-table-column label="权限标识" min-width="190">
          <template #default="{ row }">
            <code v-if="row.perms" class="perm-code">{{ row.perms }}</code>
            <span v-else class="empty-dash">—</span>
          </template>
        </el-table-column>

        <el-table-column label="排序" width="72" align="center">
          <template #default="{ row }">
            <span class="sort-badge">{{ row.sort }}</span>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="86" align="center">
          <template #default="{ row }">
            <el-switch
              v-model="row.status"
              :active-value="1"
              :inactive-value="0"
              :disabled="!canEdit"
              @change="(value: string | number | boolean) => handleStatusChange(row, Number(value))"
            />
          </template>
        </el-table-column>

        <el-table-column label="操作" width="224" fixed="right">
          <template #default="{ row }">
            <el-button v-permission="'system:menu:add'" link type="success" @click="openCreate(row.id)">新增子项</el-button>
            <el-button v-permission="'system:menu:edit'" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-permission="'system:menu:remove'" link type="danger" @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px" class="menu-dialog" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="dialog-form">
        <div class="dialog-parent">
          <span class="dialog-parent__label">所属层级</span>
          <span class="dialog-parent__value">{{ parentName }}</span>
        </div>

        <el-form-item label="菜单类型">
          <div class="type-picker">
            <button
              v-for="opt in [{ value: 1, label: '目录', hint: '一级分组' }, { value: 2, label: '菜单', hint: '对应页面' }, { value: 3, label: '按钮', hint: '操作权限' }]"
              :key="opt.value"
              type="button"
              class="type-option"
              :class="{ 'is-active': form.menuType === opt.value }"
              @click="form.menuType = opt.value"
            >
              <strong>{{ opt.label }}</strong>
              <span>{{ opt.hint }}</span>
            </button>
          </div>
        </el-form-item>

        <div class="form-grid">
          <el-form-item label="菜单名称" prop="menuName">
            <el-input v-model="form.menuName" placeholder="例如：用户管理" />
          </el-form-item>
          <el-form-item label="排序号" prop="sort">
            <el-input-number v-model="form.sort" :min="0" controls-position="right" style="width: 100%" />
          </el-form-item>
        </div>

        <div v-if="form.menuType !== 3" class="form-grid">
          <el-form-item label="路由地址">
            <el-input v-model="form.path" placeholder="例如：/system/user" />
          </el-form-item>
          <el-form-item v-if="form.menuType === 2" label="组件路径">
            <el-input v-model="form.component" placeholder="例如：system/user/index" />
          </el-form-item>
        </div>

        <div class="form-grid">
          <el-form-item v-if="form.menuType !== 3" label="图标">
            <el-select v-model="form.icon" filterable clearable placeholder="选择图标" style="width: 100%">
              <template #prefix>
                <el-icon v-if="form.icon"><component :is="resolveMenuIcon(form.icon)" /></el-icon>
              </template>
              <el-option v-for="name in ICON_OPTIONS" :key="name" :label="name" :value="name">
                <div class="icon-option">
                  <el-icon><component :is="name" /></el-icon>
                  <span>{{ name }}</span>
                </div>
              </el-option>
            </el-select>
          </el-form-item>

          <el-form-item v-if="form.menuType !== 1" label="权限标识">
            <el-input v-model="form.perms" placeholder="例如：system:user:add">
              <template #prefix><el-icon><Key /></el-icon></template>
            </el-input>
          </el-form-item>
        </div>

        <div class="form-switches">
          <div v-if="form.menuType !== 3" class="switch-item">
            <div>
              <strong>侧边栏显示</strong>
              <span>关闭后不在菜单中展示</span>
            </div>
            <el-switch v-model="form.visible" :active-value="1" :inactive-value="0" />
          </div>
          <div class="switch-item">
            <div>
              <strong>启用状态</strong>
              <span>停用后不参与权限计算</span>
            </div>
            <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
          </div>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.menu-page {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;
}

.page-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: var(--rack-ink);
}

.page-sub {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--rack-ink-muted);
}

.head-stats {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.stat-chip {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 72px;
  padding: 8px 14px;
  border-radius: 12px;
  background: var(--rack-surface);
  border: 1px solid var(--rack-line);
}

.stat-chip__num {
  font-family: var(--font-mono);
  font-size: 18px;
  font-weight: 600;
  color: var(--rack-ink);
}

.stat-chip__label {
  font-size: 11px;
  color: var(--rack-ink-muted);
  margin-top: 2px;
}

.stat-chip--ok .stat-chip__num {
  color: var(--rack-up);
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding: 14px 16px;
  border-radius: 14px;
  background: var(--rack-surface);
  border: 1px solid var(--rack-line);
}

.toolbar__filters,
.toolbar__actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.search-input {
  width: 280px;
}

.type-select {
  width: 130px;
}

.toolbar__actions :deep(.el-button) {
  border-radius: 10px;
}

.table-shell {
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--rack-line);
  background: var(--rack-surface);
}

.table-shell :deep(.el-table th.el-table__cell) {
  background: #f6f8fa;
  color: #516071;
  font-weight: 600;
  font-size: 12.5px;
}

.table-shell :deep(.el-table .el-table__cell) {
  padding: 10px 0;
}

.name-cell {
  display: flex;
  align-items: center;
  gap: 11px;
}

.icon-tile {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 10px;
  font-size: 16px;
  flex-shrink: 0;
}

.tone-dir {
  background: rgba(224, 147, 46, 0.14);
  color: #c47d20;
}

.tone-menu {
  background: rgba(45, 116, 190, 0.12);
  color: #2d74be;
}

.tone-btn {
  background: rgba(46, 158, 107, 0.13);
  color: #23845a;
}

.name-cell__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.name-cell__title {
  font-size: 13.5px;
  font-weight: 500;
  color: var(--rack-ink);
}

.name-cell__meta {
  font-size: 11px;
  color: var(--rack-ink-muted);
}

.type-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12px;
  border: 1px solid transparent;
}

.type-pill--dir {
  background: #fff6e8;
  color: #b26d12;
  border-color: #f3dcb8;
}

.type-pill--menu {
  background: #eef5fd;
  color: #2766a8;
  border-color: #cfe0f4;
}

.type-pill--btn {
  background: #eaf7f1;
  color: #237a56;
  border-color: #c4e8d8;
}

.route-cell {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.code-text {
  font-family: var(--font-mono);
  font-size: 12px;
  color: #3c4b5d;
}

.code-text--strong {
  font-weight: 500;
}

.route-cell__component {
  font-family: var(--font-mono);
  font-size: 11px;
  color: #8b97a6;
}

.perm-code {
  display: inline-block;
  padding: 3px 8px;
  border-radius: 7px;
  background: #f1f4f8;
  border: 1px solid #e2e8ef;
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: #445366;
}

.empty-dash {
  color: #b3bdc9;
}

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

/* ------------------------------ Dialog ------------------------------ */
.dialog-parent {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  margin-bottom: 16px;
  border-radius: 10px;
  background: #f6f8fb;
  border: 1px solid #e6ebf1;
}

.dialog-parent__label {
  font-size: 12px;
  color: #8a96a5;
}

.dialog-parent__value {
  font-size: 13px;
  font-weight: 500;
  color: var(--rack-ink);
}

.type-picker {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  width: 100%;
}

.type-option {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding: 10px 12px;
  border-radius: 11px;
  border: 1px solid var(--rack-line);
  background: #fff;
  cursor: pointer;
  font-family: inherit;
  text-align: left;
  transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
}

.type-option strong {
  font-size: 13px;
  color: var(--rack-ink);
}

.type-option span {
  font-size: 11px;
  color: var(--rack-ink-muted);
}

.type-option:hover {
  border-color: #c9d3de;
}

.type-option.is-active {
  border-color: var(--rack-signal);
  background: #fffaf3;
  box-shadow: 0 0 0 3px rgba(224, 147, 46, 0.12);
}

.type-option.is-active strong {
  color: #b26d12;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.dialog-form :deep(.el-form-item__label) {
  font-size: 12.5px;
  color: #4b5a6b;
  margin-bottom: 4px;
}

.dialog-form :deep(.el-input__wrapper) {
  border-radius: 10px;
}

.form-switches {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.switch-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 13px;
  border-radius: 11px;
  border: 1px solid #e5eaf0;
  background: #fafbfd;
}

.switch-item strong {
  display: block;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--rack-ink);
}

.switch-item span {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  color: var(--rack-ink-muted);
}

.icon-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

@media (max-width: 768px) {
  .form-grid,
  .form-switches {
    grid-template-columns: 1fr;
  }
  .search-input {
    width: 100%;
  }
  .toolbar__filters {
    width: 100%;
  }
}
</style>
