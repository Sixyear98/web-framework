import { download, request, type PageQuery, type PageResult } from './request'

export interface SysNotice {
  id?: number
  title: string
  content?: string
  noticeType: number // 1=通知 2=公告
  status: number // 1=正常 0=关闭
  createBy?: string
  createTime?: string
  updateTime?: string
}

export interface NoticePageQuery extends PageQuery {
  title?: string
  status?: number
}

export function pageNotices(query: NoticePageQuery) {
  return request<PageResult<SysNotice>>({ url: '/business/notice/page', method: 'get', params: query })
}

export function getNotice(id: number) {
  return request<SysNotice>({ url: `/business/notice/${id}`, method: 'get' })
}

export function createNotice(data: SysNotice) {
  return request<void>({ url: '/business/notice', method: 'post', data })
}

export function updateNotice(data: SysNotice) {
  return request<void>({ url: '/business/notice', method: 'put', data })
}

export function removeNotice(id: number) {
  return request<void>({ url: `/business/notice/${id}`, method: 'delete' })
}

export function exportNotices(params: { title?: string; status?: number }) {
  return download({ url: '/business/notice/export', method: 'get', params })
}

export function importNotices(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request<number>({
    url: '/business/notice/import',
    method: 'post',
    data: formData,
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
