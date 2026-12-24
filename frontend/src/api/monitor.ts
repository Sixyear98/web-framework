import { request } from './request'

export interface ServerInfo {
  availableProcessors: number
  systemLoadAverage: number
  jvmUsedMemory: number
  jvmMaxMemory: number
  jvmTotalMemory: number
  threadCount: number
  peakThreadCount: number
  uptimeMillis: number
  jvmVersion: string
  osName: string
}

export interface HealthStatus {
  status: 'UP' | 'DOWN'
  components?: Record<string, { status: 'UP' | 'DOWN' }>
}

export function onlineUsers() {
  return request<string[]>({ url: '/monitor/online', method: 'get' })
}

export function forceLogout(userId: string) {
  return request<void>({ url: `/monitor/online/${userId}`, method: 'delete' })
}

export function serverInfo() {
  return request<ServerInfo>({ url: '/monitor/server', method: 'get' })
}

/**
 * Actuator 健康检查响应体为 {status, components} 格式，
 * 不是本项目的 ApiResult{code,msg,data} 包装，因此用 skipUnwrap 跳过响应拦截器的解包逻辑，
 * 但仍走同一个 axios 实例（复用 baseURL/超时配置）。`/actuator/health` 在 SecurityConfig 中已放行匿名访问。
 */
export function healthStatus() {
  return request<HealthStatus>({ url: '/actuator/health', method: 'get', skipUnwrap: true })
}

