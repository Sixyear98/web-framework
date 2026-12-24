import { request, type PageQuery, type PageResult } from './request'

export interface SysOperLog {
  id: number
  title: string
  businessType: string
  method: string
  requestUri: string
  requestMethod: string
  operatorId?: number
  operatorName?: string
  operatorIp?: string
  params?: string
  status: number
  errorMsg?: string
  costMs: number
  createTime: string
}

export interface LogPageQuery extends PageQuery {
  title?: string
  status?: number
}

export function pageOperLogs(query: LogPageQuery) {
  return request<PageResult<SysOperLog>>({ url: '/system/log/page', method: 'get', params: query })
}
