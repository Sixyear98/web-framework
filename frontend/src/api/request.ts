import axios, { type AxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { useAuthStore } from '@/store/auth'
import { currentLocale } from '@/i18n'

declare module 'axios' {
  export interface AxiosRequestConfig {
    /**
     * true 时跳过 ApiResult{code,msg,data} 解包，直接返回原始响应体。
     * 用于访问不遵循本项目 envelope 的接口（如 /actuator/health）。
     */
    skipUnwrap?: boolean
  }
}

/**
 * 统一响应体，对应后端 com.framework.web.common.result.ApiResult。code===0 表示成功。
 */
export interface ApiResult<T> {
  code: number
  msg: string
  data: T
}

export interface PageResult<T> {
  records: T[]
  total: number
  pageNum: number
  pageSize: number
}

export interface PageQuery {
  pageNum?: number
  pageSize?: number
}

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 15000,
})

http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) {
    config.headers = config.headers ?? {}
    config.headers.Authorization = `Bearer ${auth.token}`
  }
  config.headers = config.headers ?? {}
  config.headers['Accept-Language'] = currentLocale()
  return config
})

http.interceptors.response.use(
  (response): any => {
    // 文件下载（blob）响应没有 ApiResult 包装，直接把整个 response 交给调用方处理。
    if (response.config.responseType === 'blob') {
      return response
    }
    // skipUnwrap：响应体不是本项目的 ApiResult 包装（如 Actuator），跳过解包直接返回原始 data。
    if (response.config.skipUnwrap) {
      return response.data
    }
    const body = response.data as ApiResult<unknown>
    if (body.code === 0) {
      return body.data
    }
    ElMessage.error(body.msg || '请求失败')
    return Promise.reject(new Error(body.msg))
  },
  (error) => {
    const status = error.response?.status
    if (status === 401 || status === 403) {
      const auth = useAuthStore()
      auth.clear()
      router.push('/login')
      ElMessage.error(status === 401 ? '未登录或登录已过期' : '没有权限执行该操作')
    } else {
      ElMessage.error(error.message || '网络异常')
    }
    return Promise.reject(error)
  },
)

/**
 * 泛型 request：非 blob 请求时，响应拦截器已把 ApiResult.data 解包出来，
 * 这里的返回类型直接标注成业务数据类型 T，调用方不用再关心 envelope。
 */
export function request<T>(config: AxiosRequestConfig): Promise<T> {
  return http.request(config) as unknown as Promise<T>
}

export function download(config: AxiosRequestConfig): Promise<Blob> {
  return http.request({ ...config, responseType: 'blob' }).then((res: any) => res.data)
}

export default http
