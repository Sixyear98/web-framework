import { request, type PageQuery, type PageResult } from './request'

export interface SysRole {
  id?: number
  roleCode: string
  roleType?: string
  roleName: string
  status: number
  remark?: string
  createTime?: string
  updateTime?: string
  menuIds?: number[]
  allowPermissions?: string[]
  denyPermissions?: string[]
  effectivePermissions?: string[]
}

export interface RoleTypePreset {
  value: string
  label: string
  description: string
  defaultMenuIds: number[]
  defaultPermissions: string[]
}

export interface RolePageQuery extends PageQuery {
  roleName?: string
  roleType?: string
  status?: number
}

export function listRoleTypes() {
  return request<RoleTypePreset[]>({ url: '/system/role/types', method: 'get' })
}

export function listRoles() {
  return request<SysRole[]>({ url: '/system/role/list', method: 'get' })
}

export function pageRoles(query: RolePageQuery) {
  return request<PageResult<SysRole>>({ url: '/system/role/page', method: 'get', params: query })
}

export function getRole(id: number) {
  return request<SysRole>({ url: `/system/role/${id}`, method: 'get' })
}

export function createRole(data: SysRole) {
  return request<void>({ url: '/system/role', method: 'post', data })
}

export function updateRole(data: SysRole) {
  return request<void>({ url: '/system/role', method: 'put', data })
}

export function removeRole(id: number) {
  return request<void>({ url: `/system/role/${id}`, method: 'delete' })
}
