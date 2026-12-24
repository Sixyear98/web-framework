import { request, type PageQuery, type PageResult } from './request'

export interface SysDictType {
  id?: number
  dictName: string
  dictType: string
  status: number
  remark?: string
  createTime?: string
  updateTime?: string
}

export interface SysDictData {
  id?: number
  dictType: string
  dictLabel: string
  dictValue: string
  sort: number
  status: number
  remark?: string
  createTime?: string
}

export interface DictTypePageQuery extends PageQuery {
  dictName?: string
}

export interface DictDataPageQuery extends PageQuery {
  dictType?: string
}

export function pageDictTypes(query: DictTypePageQuery) {
  return request<PageResult<SysDictType>>({ url: '/system/dict/type/page', method: 'get', params: query })
}

export function getDictType(id: number) {
  return request<SysDictType>({ url: `/system/dict/type/${id}`, method: 'get' })
}

export function createDictType(data: SysDictType) {
  return request<void>({ url: '/system/dict/type', method: 'post', data })
}

export function updateDictType(data: SysDictType) {
  return request<void>({ url: '/system/dict/type', method: 'put', data })
}

export function removeDictType(id: number) {
  return request<void>({ url: `/system/dict/type/${id}`, method: 'delete' })
}

export function dictOptions(dictType: string) {
  return request<SysDictData[]>({ url: `/system/dict/data/options/${dictType}`, method: 'get' })
}

export function pageDictData(query: DictDataPageQuery) {
  return request<PageResult<SysDictData>>({ url: '/system/dict/data/page', method: 'get', params: query })
}

export function createDictData(data: SysDictData) {
  return request<void>({ url: '/system/dict/data', method: 'post', data })
}

export function updateDictData(data: SysDictData) {
  return request<void>({ url: '/system/dict/data', method: 'put', data })
}

export function removeDictData(id: number) {
  return request<void>({ url: `/system/dict/data/${id}`, method: 'delete' })
}
