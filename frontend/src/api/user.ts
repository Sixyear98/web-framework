import { request, type PageQuery, type PageResult } from './request'

export interface SysUser {
  id?: number
  username: string
  password?: string
  nickname: string
  email?: string
  phone?: string
  avatar?: string
  status: number
  remark?: string
  createTime?: string
  updateTime?: string
  roleIds?: number[]
}

export interface UserPageQuery extends PageQuery {
  username?: string
  status?: number
}

export function pageUsers(query: UserPageQuery) {
  return request<PageResult<SysUser>>({ url: '/system/user/page', method: 'get', params: query })
}

export function getUser(id: number) {
  return request<SysUser>({ url: `/system/user/${id}`, method: 'get' })
}

export function createUser(data: SysUser) {
  return request<void>({ url: '/system/user', method: 'post', data })
}

export function updateUser(data: SysUser) {
  return request<void>({ url: '/system/user', method: 'put', data })
}

export function removeUser(id: number) {
  return request<void>({ url: `/system/user/${id}`, method: 'delete' })
}
