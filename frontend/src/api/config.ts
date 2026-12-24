import { request, type PageQuery, type PageResult } from './request'

export interface SysConfig {
  id?: number
  configName: string
  configKey: string
  configValue: string
  remark?: string
  createTime?: string
  updateTime?: string
}

export interface ConfigPageQuery extends PageQuery {
  configName?: string
}

export function pageConfigs(query: ConfigPageQuery) {
  return request<PageResult<SysConfig>>({ url: '/system/config/page', method: 'get', params: query })
}

export function getConfig(id: number) {
  return request<SysConfig>({ url: `/system/config/${id}`, method: 'get' })
}

export function createConfig(data: SysConfig) {
  return request<void>({ url: '/system/config', method: 'post', data })
}

export function updateConfig(data: SysConfig) {
  return request<void>({ url: '/system/config', method: 'put', data })
}

export function removeConfig(id: number) {
  return request<void>({ url: `/system/config/${id}`, method: 'delete' })
}
