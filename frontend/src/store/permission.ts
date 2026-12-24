import { defineStore } from 'pinia'
import type { SysMenu } from '@/api/menu'

const ROLE_KEY = 'web_admin_roles'
const PERM_KEY = 'web_admin_perms'

/**
 * 角色码/权限码：登录时随 LoginResponse 一次性下发，全程本地持有，
 * 页面权限判断（v-permission 指令、@PreAuthorize 对应的按钮显隐）不再逐次请求后端。
 *
 * routesGenerated 标记动态路由是否已通过 /system/menu/routes 注册进 Vue Router——
 * 只在登录后或应用刷新且 token 存在但未注册过路由时触发一次，避免重复 addRoute。
 */
export const usePermissionStore = defineStore('permission', {
  state: () => ({
    roleCodes: JSON.parse(localStorage.getItem(ROLE_KEY) || '[]') as string[],
    permissions: JSON.parse(localStorage.getItem(PERM_KEY) || '[]') as string[],
    menuRoutes: [] as SysMenu[],
    routesGenerated: false,
  }),
  actions: {
    setAuthorities(roleCodes: string[], permissions: string[]) {
      this.roleCodes = roleCodes
      this.permissions = permissions
      localStorage.setItem(ROLE_KEY, JSON.stringify(roleCodes))
      localStorage.setItem(PERM_KEY, JSON.stringify(permissions))
    },
    setMenuRoutes(menus: SysMenu[]) {
      this.menuRoutes = menus
    },
    hasPermission(code: string) {
      return this.permissions.includes(code)
    },
    clear() {
      this.roleCodes = []
      this.permissions = []
      this.menuRoutes = []
      this.routesGenerated = false
      localStorage.removeItem(ROLE_KEY)
      localStorage.removeItem(PERM_KEY)
    },
  },
})
