import { request } from './request'

export interface SysMenu {
  id?: number
  parentId: number
  menuName: string
  menuType: number // 1=目录 2=菜单 3=按钮
  path?: string
  component?: string
  icon?: string
  perms?: string
  sort: number
  visible?: number // 1=显示 0=隐藏
  status?: number // 1=启用 0=停用
  createTime?: string
  updateTime?: string
  children?: SysMenu[]
}

export function menuTree() {
  return request<SysMenu[]>({ url: '/system/menu/tree', method: 'get' })
}

export function menuRoutes() {
  return request<SysMenu[]>({ url: '/system/menu/routes', method: 'get' })
}

export function createMenu(data: SysMenu) {
  return request<void>({ url: '/system/menu', method: 'post', data })
}

export function updateMenu(data: SysMenu) {
  return request<void>({ url: '/system/menu', method: 'put', data })
}

export function removeMenu(id: number) {
  return request<void>({ url: `/system/menu/${id}`, method: 'delete' })
}
