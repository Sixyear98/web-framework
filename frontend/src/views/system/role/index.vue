<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import {
  createRole,
  getRole,
  listRoleTypes,
  pageRoles,
  removeRole,
  updateRole,
  type RolePageQuery,
  type RoleTypePreset,
  type SysRole,
} from '@/api/role'
import { menuTree, type SysMenu } from '@/api/menu'
import { usePagination } from '@/composables/usePagination'
import { resolveMenuIcon } from '@/layout/menu'

interface TreeNode extends SysMenu {
  children?: TreeNode[]
}

interface PermissionItem {
  code: string
  label: string
  group: string
  groupLabel: string
  menuId: number
  menuName: string
  menuType: number
  menuStatus: number
}

type OverrideState = 'inherit' | 'allow' | 'deny'

const GROUP_ORDER = ['system', 'business', 'monitor', 'other']
const GROUP_LABELS: Record<string, string> = {
  system: '系统管理',
  business: '业务管理',
  monitor: '监控',
  other: '其他权限',
}

const PERM_STATES: Array<{ value: OverrideState; label: string }> = [
  { value: 'inherit', label: '继承' },
  { value: 'allow', label: '开启' },
  { value: 'deny', label: '屏蔽' },
]

const ROLE_TYPE_TONE: Record<string, string> = {
  SUPER_ADMIN: 'amber',
  SYSTEM_ADMIN: 'blue',
  BUSINESS_ADMIN: 'green',
  MONITOR: 'purple',
  AUDITOR: 'slate',
  CUSTOM: 'gray',
}

const query = reactive<RolePageQuery>({ roleName: '', roleType: '', status: undefined })
const { loading, records, page, search, fetch } = usePagination<SysRole, RolePageQuery>(pageRoles, () => query)

const roleTypes = ref<RoleTypePreset[]>([])
const menus = ref<TreeNode[]>([])

const roleTypeMap = computed(() => {
  const map: Record<string, RoleTypePreset> = {}
  for (const preset of roleTypes.value) map[preset.value] = preset
  return map
})

function roleTypeLabel(value?: string): string {
  const key = value || 'CUSTOM'
  return roleTypeMap.value[key]?.label || key
}

function roleTypeTone(value?: string): string {
  return ROLE_TYPE_TONE[value || 'CUSTOM'] || 'gray'
}

/* ------------------------------ 弹窗状态 ------------------------------ */
const dialogVisible = ref(false)
const dialogTitle = ref('新增角色')
const formRef = ref<FormInstance>()
const activeTab = ref<'menu' | 'perm'>('menu')
const menuSearch = ref('')
const permSearch = ref('')
const selectedMenuIds = ref<number[]>([])
const allowPermissions = ref<string[]>([])
const denyPermissions = ref<string[]>([])

const menuTreeRef = ref<{
  setCheckedKeys: (keys: number[], leafOnly?: boolean) => void
  getCheckedKeys: (leafOnly?: boolean) => Array<string | number>
  filter: (value: string) => void
} | null>(null)

const form = reactive<SysRole>({
  roleCode: '',
  roleType: 'CUSTOM',
  roleName: '',
  status: 1,
  remark: '',
})

const rules: FormRules = {
  roleCode: [{ required: true, message: '请输入角色编码', trigger: 'blur' }],
  roleName: [{ required: true, message: '请输入角色名称', trigger: 'blur' }],
}

const currentPreset = computed(() => roleTypeMap.value[form.roleType || 'CUSTOM'])

const permissionItems = computed<PermissionItem[]>(() => {
  const list: PermissionItem[] = []
  const seen = new Set<string>()
  const walk = (nodes: TreeNode[]) => {
    for (const menu of nodes) {
      if (menu.perms && !seen.has(menu.perms) && menu.id !== undefined) {
        seen.add(menu.perms)
        const group = GROUP_LABELS[menu.perms.split(':')[0]] ? menu.perms.split(':')[0] : 'other'
        list.push({
          code: menu.perms,
          label: menu.menuName,
          group,
          groupLabel: GROUP_LABELS[group],
          menuId: menu.id,
          menuName: menu.menuName,
          menuType: menu.menuType,
          menuStatus: menu.status ?? 1,
        })
      }
      if (menu.children?.length) walk(menu.children)
    }
  }
  walk(menus.value)
  return list.sort((a, b) => {
    const ga = GROUP_ORDER.indexOf(a.group)
    const gb = GROUP_ORDER.indexOf(b.group)
    if (ga !== gb) return ga - gb
    return a.label.localeCompare(b.label, 'zh-CN')
  })
})

const permissionGroups = computed(() => {
  const kw = permSearch.value.trim().toLowerCase()
  const groups = new Map<string, PermissionItem[]>()
  for (const item of permissionItems.value) {
    if (
      kw &&
      ![item.code, item.label, item.groupLabel].some((value) => value.toLowerCase().includes(kw))
    ) {
      continue
    }
    if (!groups.has(item.group)) groups.set(item.group, [])
    groups.get(item.group)!.push(item)
  }
  return GROUP_ORDER.filter((key) => groups.has(key)).map((key) => ({
    key,
    label: GROUP_LABELS[key],
    items: groups.get(key)!,
  }))
})

const selectedMenuSet = computed(() => new Set(selectedMenuIds.value))

function isBaseGranted(item: PermissionItem): boolean {
  return item.menuStatus === 1 && selectedMenuSet.value.has(item.menuId)
}

function overrideState(code: string): OverrideState {
  if (denyPermissions.value.includes(code)) return 'deny'
  if (allowPermissions.value.includes(code)) return 'allow'
  return 'inherit'
}

function isEffective(item: PermissionItem): boolean {
  const state = overrideState(item.code)
  if (state === 'deny') return false
  if (state === 'allow') return true
  return isBaseGranted(item)
}

function setPermissionState(code: string, state: OverrideState) {
  const nextAllow = allowPermissions.value.filter((item) => item !== code)
  const nextDeny = denyPermissions.value.filter((item) => item !== code)
  allowPermissions.value = state === 'allow' ? [...nextAllow, code] : nextAllow
  denyPermissions.value = state === 'deny' ? [...nextDeny, code] : nextDeny
}

const effectivePermissionCount = computed(() => {
  const codes = new Set<string>()
  for (const item of permissionItems.value) {
    if (isEffective(item)) codes.add(item.code)
  }
  for (const code of allowPermissions.value) codes.add(code)
  for (const code of denyPermissions.value) codes.delete(code)
  return codes.size
})

function filterMenuNode(value: string, data: TreeNode): boolean {
  if (!value || !value.trim()) return true
  const kw = value.trim().toLowerCase()
  return [data.menuName, data.path, data.component, data.perms]
    .some((item) => (item || '').toLowerCase().includes(kw))
}

watch(menuSearch, (value) => {
  menuTreeRef.value?.filter(value)
})

function syncTreeChecked() {
  nextTick(() => {
    const apply = () => {
      menuTreeRef.value?.setCheckedKeys([...selectedMenuIds.value], false)
      menuTreeRef.value?.filter(menuSearch.value)
    }
    if (menuTreeRef.value) apply()
    else window.setTimeout(apply, 60)
  })
}

function handleMenuCheck() {
  const keys = menuTreeRef.value?.getCheckedKeys(false) ?? []
  selectedMenuIds.value = keys.map(Number)
}

function chooseRoleType(preset: RoleTypePreset) {
  form.roleType = preset.value
  selectedMenuIds.value = [...preset.defaultMenuIds]
  allowPermissions.value = []
  denyPermissions.value = []
  syncTreeChecked()
}

function selectAllMenus() {
  const ids: number[] = []
  const walk = (nodes: TreeNode[]) => {
    for (const node of nodes) {
      if (node.id !== undefined) ids.push(node.id)
      if (node.children?.length) walk(node.children)
    }
  }
  walk(menus.value)
  selectedMenuIds.value = ids
  syncTreeChecked()
}

function clearMenus() {
  selectedMenuIds.value = []
  syncTreeChecked()
}

/* ------------------------------ 表单操作 ------------------------------ */
function resetForm() {
  formRef.value?.resetFields()
  Object.assign(form, {
    id: undefined,
    roleCode: '',
    roleType: 'CUSTOM',
    roleName: '',
    status: 1,
    remark: '',
  })
  selectedMenuIds.value = []
  allowPermissions.value = []
  denyPermissions.value = []
  menuSearch.value = ''
  permSearch.value = ''
  activeTab.value = 'menu'
}

function openCreate() {
  resetForm()
  dialogTitle.value = '新增角色'
  dialogVisible.value = true
  syncTreeChecked()
}

async function openEdit(row: SysRole) {
  resetForm()
  const detail = await getRole(row.id!)
  Object.assign(form, {
    id: detail.id,
    roleCode: detail.roleCode,
    roleType: detail.roleType || 'CUSTOM',
    roleName: detail.roleName,
    status: detail.status,
    remark: detail.remark,
  })
  selectedMenuIds.value = [...(detail.menuIds || [])]
  allowPermissions.value = [...(detail.allowPermissions || [])]
  denyPermissions.value = [...(detail.denyPermissions || [])]
  dialogTitle.value = '编辑角色'
  dialogVisible.value = true
  syncTreeChecked()
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  const payload: SysRole = {
    id: form.id,
    roleCode: form.roleCode,
    roleType: form.roleType,
    roleName: form.roleName,
    status: form.status,
    remark: form.remark,
    menuIds: [...selectedMenuIds.value],
    allowPermissions: [...allowPermissions.value],
    denyPermissions: [...denyPermissions.value],
  }
  if (payload.id) {
    await updateRole(payload)
  } else {
    await createRole(payload)
  }
  ElMessage.success('保存成功，权限变更将在用户重新登录后生效')
  dialogVisible.value = false
  fetch()
}

async function handleRemove(row: SysRole) {
  await ElMessageBox.confirm(`确认删除角色「${row.roleName}」？`, '提示', { type: 'warning' })
  await removeRole(row.id!)
  ElMessage.success('删除成功')
  fetch()
}

async function loadBaseData() {
  const [types, tree] = await Promise.all([listRoleTypes(), menuTree()])
  roleTypes.value = types
  menus.value = tree as TreeNode[]
}

onMounted(async () => {
  await loadBaseData()
  search()
})
</script>

<template>
  <div class="role-page">
    <div class="page-head">
      <div>
        <h2 class="page-title">角色管理</h2>
        <p class="page-sub">按角色类型套用默认权限，并可为指定角色开启或屏蔽具体权限点。</p>
      </div>
      <el-button v-permission="'system:role:add'" type="primary" @click="openCreate">
        <el-icon><Plus /></el-icon>
        新增角色
      </el-button>
    </div>

    <div class="toolbar">
      <el-form :inline="true" :model="query" class="filter-form" @submit.prevent="search">
        <el-form-item label="角色名称">
          <el-input v-model="query.roleName" placeholder="输入角色名称" clearable @keyup.enter="search" />
        </el-form-item>
        <el-form-item label="角色类型">
          <el-select v-model="query.roleType" placeholder="全部类型" clearable style="width: 150px">
            <el-option v-for="preset in roleTypes" :key="preset.value" :label="preset.label" :value="preset.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="query.status" placeholder="全部" clearable style="width: 110px">
            <el-option label="启用" :value="1" />
            <el-option label="停用" :value="0" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">查询</el-button>
          <el-button @click="fetch">刷新</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="table-shell">
      <el-table v-loading="loading" :data="records" border>
        <el-table-column label="角色" min-width="200">
          <template #default="{ row }">
            <div class="role-cell">
              <span class="role-avatar" :class="`tone-${roleTypeTone(row.roleType)}`">
                {{ (row.roleName || 'R').slice(0, 1) }}
              </span>
              <div class="role-cell__text">
                <span class="role-cell__name">{{ row.roleName }}</span>
                <code class="role-cell__code">{{ row.roleCode }}</code>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="角色类型" min-width="180">
          <template #default="{ row }">
            <div class="type-cell">
              <span class="type-pill" :class="`type-pill--${roleTypeTone(row.roleType)}`">
                {{ roleTypeLabel(row.roleType) }}
              </span>
              <span class="type-cell__desc">{{ roleTypeMap[row.roleType || 'CUSTOM']?.description }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="生效权限" width="120" align="center">
          <template #default="{ row }">
            <span class="perm-count">
              <strong>{{ row.effectivePermissions?.length ?? 0 }}</strong>
              <span>项</span>
            </span>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'" effect="light">
              {{ row.status === 1 ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="remark" label="备注" min-width="180" show-overflow-tooltip />

        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button v-permission="'system:role:edit'" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button v-permission="'system:role:remove'" link type="danger" @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-pagination
      v-model:current-page="page.pageNum"
      v-model:page-size="page.pageSize"
      :total="page.total"
      layout="total, prev, pager, next, sizes"
      class="pager"
      @current-change="fetch"
      @size-change="search"
    />

    <!-- 新增 / 编辑角色 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="900px" top="4vh" class="role-dialog">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="role-form">
        <div class="form-grid form-grid--three">
          <el-form-item label="角色编码" prop="roleCode">
            <el-input v-model="form.roleCode" placeholder="例如：SYSTEM_ADMIN" />
          </el-form-item>
          <el-form-item label="角色名称" prop="roleName">
            <el-input v-model="form.roleName" placeholder="例如：系统管理员" />
          </el-form-item>
          <el-form-item label="状态">
            <div class="form-switch-row">
              <el-switch v-model="form.status" :active-value="1" :inactive-value="0" />
              <span>{{ form.status === 1 ? '启用' : '停用' }}</span>
            </div>
          </el-form-item>
        </div>

        <el-form-item label="角色类型">
          <div class="role-type-grid">
            <button
              v-for="preset in roleTypes"
              :key="preset.value"
              type="button"
              class="role-type-card"
              :class="{ 'is-active': form.roleType === preset.value }"
              @click="chooseRoleType(preset)"
            >
              <div class="role-type-card__head">
                <span class="type-pill" :class="`type-pill--${roleTypeTone(preset.value)}`">{{ preset.label }}</span>
                <el-icon v-if="form.roleType === preset.value" class="role-type-card__check"><Check /></el-icon>
              </div>
              <p>{{ preset.description }}</p>
              <div class="role-type-card__meta">
                <span>{{ preset.defaultMenuIds.length }} 个菜单</span>
                <span>{{ preset.defaultPermissions.length }} 项权限</span>
              </div>
            </button>
          </div>
          <p v-if="currentPreset" class="type-hint">
            已选「{{ currentPreset.label }}」：切换类型会套用默认菜单与权限，可继续在下方向微调。
          </p>
        </el-form-item>

        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="选填" />
        </el-form-item>

        <el-tabs v-model="activeTab" class="perm-tabs">
          <el-tab-pane name="menu">
            <template #label>
              <span class="tab-label">
                <el-icon><Menu /></el-icon>
                菜单权限
                <em>{{ selectedMenuIds.length }}</em>
              </span>
            </template>

            <div class="panel-toolbar">
              <el-input v-model="menuSearch" placeholder="搜索菜单名称 / 路由 / 权限标识" clearable class="panel-search">
                <template #prefix><el-icon><Search /></el-icon></template>
              </el-input>
              <div class="panel-toolbar__actions">
                <el-button size="small" @click="selectAllMenus">全选</el-button>
                <el-button size="small" @click="clearMenus">清空</el-button>
              </div>
            </div>
            <p class="panel-hint">菜单权限决定侧边栏/路由可见性；菜单上的 perms 会作为基础权限点，精确操作可在「权限点配置」中开启或屏蔽。</p>

            <div class="tree-wrap">
              <el-tree
                ref="menuTreeRef"
                :data="menus"
                node-key="id"
                show-checkbox
                check-strictly
                default-expand-all
                :filter-node-method="filterMenuNode"
                :props="{ label: 'menuName', children: 'children' }"
                @check="handleMenuCheck"
              >
                <template #default="{ data }">
                  <div class="tree-node">
                    <span class="tree-node__icon">
                      <el-icon><component :is="resolveMenuIcon(data.icon)" /></el-icon>
                    </span>
                    <span class="tree-node__name">{{ data.menuName }}</span>
                    <span class="tree-node__type">{{ data.menuType === 1 ? '目录' : data.menuType === 2 ? '菜单' : '按钮' }}</span>
                    <code v-if="data.perms" class="tree-node__perm">{{ data.perms }}</code>
                  </div>
                </template>
              </el-tree>
              <div v-if="menus.length === 0" class="panel-empty">暂无菜单数据</div>
            </div>
          </el-tab-pane>

          <el-tab-pane name="perm">
            <template #label>
              <span class="tab-label">
                <el-icon><Key /></el-icon>
                权限点配置
                <em>{{ effectivePermissionCount }}</em>
              </span>
            </template>

            <div class="perm-summary">
              <div class="perm-summary__item">
                <span class="dot dot--on"></span>
                <span>生效权限</span>
                <strong>{{ effectivePermissionCount }}</strong>
              </div>
              <div class="perm-summary__item">
                <span class="dot dot--allow"></span>
                <span>显式开启</span>
                <strong>{{ allowPermissions.length }}</strong>
              </div>
              <div class="perm-summary__item">
                <span class="dot dot--deny"></span>
                <span>显式屏蔽</span>
                <strong>{{ denyPermissions.length }}</strong>
              </div>
            </div>

            <div class="panel-toolbar">
              <el-input v-model="permSearch" placeholder="搜索权限名称 / 权限标识" clearable class="panel-search">
                <template #prefix><el-icon><Search /></el-icon></template>
              </el-input>
              <span class="panel-hint panel-hint--inline">屏蔽优先级最高：即使菜单已授权，被屏蔽的权限也不会生效。</span>
            </div>

            <div class="perm-list">
              <template v-for="group in permissionGroups" :key="group.key">
                <div class="perm-group-head">
                  <span>{{ group.label }}</span>
                  <span class="perm-group-head__count">{{ group.items.length }} 项</span>
                </div>
                <div v-for="item in group.items" :key="item.code" class="perm-row" :class="`is-${overrideState(item.code)}`">
                  <div class="perm-row__main">
                    <span class="perm-row__status" :class="isEffective(item) ? 'is-on' : 'is-off'"></span>
                    <div class="perm-row__text">
                      <strong>{{ item.label }}</strong>
                      <code>{{ item.code }}</code>
                    </div>
                  </div>
                  <div class="perm-row__meta">
                    <span class="base-tag" :class="{ 'is-on': isBaseGranted(item) }">
                      {{ isBaseGranted(item) ? '菜单已授权' : '菜单未授权' }}
                    </span>
                    <span class="effective-tag" :class="isEffective(item) ? 'is-on' : 'is-off'">
                      {{ isEffective(item) ? '生效' : '未生效' }}
                    </span>
                    <div class="segmented" role="group" :aria-label="`${item.label} 权限策略`">
                      <button
                        v-for="opt in PERM_STATES"
                        :key="opt.value"
                        type="button"
                        class="segmented__btn"
                        :class="[{ 'is-active': overrideState(item.code) === opt.value }, `is-${opt.value}`]"
                        @click="setPermissionState(item.code, opt.value)"
                      >
                        {{ opt.label }}
                      </button>
                    </div>
                  </div>
                </div>
              </template>
              <div v-if="permissionGroups.length === 0" class="panel-empty">没有匹配的权限点</div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <span class="footer-hint">
            <el-icon><InfoFilled /></el-icon>
            权限保存在角色上，变更后相关用户需重新登录才会更新 JWT 权限集合
          </span>
          <div>
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" @click="handleSubmit">保存</el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.role-page {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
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

.page-head :deep(.el-button) {
  border-radius: 10px;
}

.toolbar {
  padding: 14px 16px 0;
  border-radius: 14px;
  background: var(--rack-surface);
  border: 1px solid var(--rack-line);
}

.filter-form :deep(.el-form-item) {
  margin-bottom: 14px;
}

.filter-form :deep(.el-input__wrapper),
.filter-form :deep(.el-select__wrapper) {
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

.role-cell {
  display: flex;
  align-items: center;
  gap: 11px;
}

.role-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 11px;
  font-size: 14px;
  font-weight: 600;
  flex-shrink: 0;
}

.role-cell__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.role-cell__name {
  font-size: 13.5px;
  font-weight: 500;
  color: var(--rack-ink);
}

.role-cell__code {
  font-family: var(--font-mono);
  font-size: 11px;
  color: #8b97a6;
}

.type-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.type-cell__desc {
  font-size: 11px;
  color: #8b97a6;
  line-height: 1.5;
}

.type-pill {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12px;
  border: 1px solid transparent;
}

.tone-amber { background: #fff4e3; color: #b26d12; }
.tone-blue { background: #eef5fd; color: #2766a8; }
.tone-green { background: #eaf7f1; color: #237a56; }
.tone-purple { background: #f2eefc; color: #6a4bb8; }
.tone-slate { background: #eef2f6; color: #4b5b6d; }
.tone-gray { background: #f3f5f8; color: #647080; }

.type-pill--amber { background: #fff4e3; color: #b26d12; border-color: #f3dcb8; }
.type-pill--blue { background: #eef5fd; color: #2766a8; border-color: #cfe0f4; }
.type-pill--green { background: #eaf7f1; color: #237a56; border-color: #c4e8d8; }
.type-pill--purple { background: #f2eefc; color: #6a4bb8; border-color: #ddd2f4; }
.type-pill--slate { background: #eef2f6; color: #4b5b6d; border-color: #d8e0e8; }
.type-pill--gray { background: #f3f5f8; color: #647080; border-color: #e1e6ec; }

.perm-count {
  display: inline-flex;
  align-items: baseline;
  gap: 3px;
  font-family: var(--font-mono);
}

.perm-count strong {
  font-size: 16px;
  color: var(--rack-ink);
}

.perm-count span {
  font-size: 11px;
  color: var(--rack-ink-muted);
}

.pager {
  justify-content: flex-end;
}

/* ------------------------------ Dialog ------------------------------ */
.role-form :deep(.el-form-item__label) {
  font-size: 12.5px;
  color: #4b5a6b;
  margin-bottom: 4px;
}

:global(.role-dialog .el-dialog__body) {
  max-height: calc(88vh - 150px);
  overflow-y: auto;
  padding-top: 8px;
  padding-bottom: 8px;
}

:global(.role-dialog .el-dialog__header) {
  padding-bottom: 10px;
}

.role-form :deep(.el-input__wrapper),
.role-form :deep(.el-textarea__inner) {
  border-radius: 10px;
}

.form-grid {
  display: grid;
  gap: 14px;
}

.form-grid--three {
  grid-template-columns: 1fr 1fr 140px;
}

.form-switch-row {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 32px;
  font-size: 13px;
  color: #4b5a6b;
}

.role-type-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  width: 100%;
}

.role-type-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 11px 12px;
  border-radius: 12px;
  border: 1px solid var(--rack-line);
  background: #fff;
  font-family: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;
}

.role-type-card:hover {
  border-color: #c4cfdb;
}

.role-type-card.is-active {
  border-color: var(--rack-signal);
  background: #fffbf5;
  box-shadow: 0 0 0 3px rgba(224, 147, 46, 0.12);
}

.role-type-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.role-type-card__check {
  color: var(--rack-signal);
  font-size: 14px;
}

.role-type-card p {
  margin: 0;
  font-size: 11px;
  line-height: 1.55;
  color: #7a8796;
  min-height: 34px;
}

.role-type-card__meta {
  display: flex;
  justify-content: space-between;
  font-size: 10.5px;
  color: #9aa5b3;
  font-family: var(--font-mono);
}

.type-hint {
  width: 100%;
  margin: 10px 0 0;
  font-size: 12px;
  color: #8a96a5;
  line-height: 1.6;
}

.perm-tabs :deep(.el-tabs__header) {
  margin-bottom: 12px;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}

.tab-label em {
  font-style: normal;
  font-family: var(--font-mono);
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 999px;
  background: #eef2f6;
  color: #586678;
}

.panel-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.panel-search {
  width: 280px;
}

.panel-toolbar__actions {
  display: flex;
  gap: 8px;
}

.panel-hint {
  margin: 0 0 10px;
  font-size: 12px;
  line-height: 1.6;
  color: #8a96a5;
}

.panel-hint--inline {
  margin: 0;
  font-size: 11.5px;
}

.tree-wrap {
  max-height: 340px;
  overflow: auto;
  padding: 8px 6px;
  border-radius: 12px;
  border: 1px solid #e6ebf1;
  background: #fafbfd;
}

.tree-wrap :deep(.el-tree) {
  background: transparent;
}

.tree-wrap :deep(.el-tree-node__content) {
  height: 34px;
  border-radius: 8px;
  transition: background 0.15s ease;
}

.tree-wrap :deep(.el-tree-node__content:hover) {
  background: #eef3f8;
}

.tree-node {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  font-size: 13px;
}

.tree-node__icon {
  display: inline-flex;
  color: #7d8a99;
  font-size: 14px;
}

.tree-node__name {
  color: var(--rack-ink);
}

.tree-node__type {
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 5px;
  background: #e9eef4;
  color: #617182;
}

.tree-node__perm {
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: #8a96a5;
}

.perm-summary {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.perm-summary__item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 12px;
  border-radius: 10px;
  border: 1px solid #e6ebf1;
  background: #fafbfd;
  font-size: 12px;
  color: #5b6878;
}

.perm-summary__item strong {
  font-family: var(--font-mono);
  color: var(--rack-ink);
}

.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.dot--on { background: #2e9e6b; }
.dot--allow { background: #2d74be; }
.dot--deny { background: #d6483f; }

.perm-list {
  max-height: 340px;
  overflow: auto;
  padding-right: 4px;
}

.perm-group-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 4px 6px;
  font-size: 12px;
  font-weight: 600;
  color: #516071;
  position: sticky;
  top: 0;
  background: #fff;
  z-index: 1;
}

.perm-group-head__count {
  font-weight: 400;
  font-size: 11px;
  color: #96a1ae;
}

.perm-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 10px;
  margin-bottom: 6px;
  border-radius: 10px;
  border: 1px solid #e7ecf2;
  background: #fff;
  transition: border-color 0.16s ease, background 0.16s ease;
}

.perm-row.is-allow {
  border-color: #c5dbf1;
  background: #f8fbff;
}

.perm-row.is-deny {
  border-color: #f0c7c3;
  background: #fffafa;
}

.perm-row__main {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
}

.perm-row__status {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.perm-row__status.is-on {
  background: #2e9e6b;
  box-shadow: 0 0 0 3px rgba(46, 158, 107, 0.12);
}

.perm-row__status.is-off {
  background: #c6cfda;
}

.perm-row__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.perm-row__text strong {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--rack-ink);
}

.perm-row__text code {
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: #8a96a5;
}

.perm-row__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.base-tag,
.effective-tag {
  font-size: 10.5px;
  padding: 2px 7px;
  border-radius: 6px;
  white-space: nowrap;
}

.base-tag {
  background: #f1f4f8;
  color: #8a96a5;
}

.base-tag.is-on {
  background: #eef5fd;
  color: #2766a8;
}

.effective-tag.is-on {
  background: #eaf7f1;
  color: #237a56;
}

.effective-tag.is-off {
  background: #f3f5f8;
  color: #9aa5b3;
}

.segmented {
  display: inline-flex;
  padding: 2px;
  border-radius: 9px;
  background: #f0f3f7;
  gap: 2px;
}

.segmented__btn {
  border: none;
  background: transparent;
  padding: 4px 9px;
  border-radius: 7px;
  font-family: inherit;
  font-size: 11px;
  color: #6c7a8b;
  cursor: pointer;
  transition: background 0.16s ease, color 0.16s ease, box-shadow 0.16s ease;
}

.segmented__btn:hover {
  color: var(--rack-ink);
}

.segmented__btn.is-active {
  background: #fff;
  color: var(--rack-ink);
  box-shadow: 0 1px 4px rgba(16, 24, 34, 0.12);
}

.segmented__btn.is-active.is-allow {
  color: #2766a8;
}

.segmented__btn.is-active.is-deny {
  color: #c2413a;
}

.panel-empty {
  padding: 26px 0;
  text-align: center;
  font-size: 12.5px;
  color: #98a3b1;
}

.dialog-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.footer-hint {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: #8a96a5;
}

@media (max-width: 768px) {
  .form-grid--three,
  .role-type-grid {
    grid-template-columns: 1fr;
  }
  .panel-search {
    width: 100%;
  }
  .perm-row {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
