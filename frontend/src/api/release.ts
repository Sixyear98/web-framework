import { request } from './request'

export interface ReleaseBranchInfo {
  repoReady: boolean
  repoDir: string
  remote: string
  backendDir: string
  backendDistDir: string
  frontendDir: string
  publishDir: string
  hasDeployCommand: boolean
  currentBranch: string
  branches: string[]
  message: string
}

export type ReleaseStatus = 'running' | 'success' | 'failed'
export type ReleaseStage = 'prepare' | 'git' | 'backend' | 'frontend' | 'publish' | 'done'

export interface ReleaseTask {
  id: string
  branch: string
  operator: string
  status: ReleaseStatus
  stage: ReleaseStage
  exitCode: number | null
  startedAt: string
  finishedAt: string | null
  logFile: string
}

export interface ReleaseSnapshot {
  task: ReleaseTask
  lines: string[]
  offset: number
  nextOffset: number
}

export function releaseInfo() {
  return request<ReleaseBranchInfo>({ url: '/system/release/info', method: 'get' })
}

export function startRelease(branch: string) {
  return request<ReleaseSnapshot>({ url: '/system/release/start', method: 'post', data: { branch } })
}

export function currentRelease() {
  return request<ReleaseSnapshot | null>({ url: '/system/release/current', method: 'get' })
}

export function releaseTask(taskId: string, offset = 0) {
  return request<ReleaseSnapshot>({
    url: `/system/release/task/${taskId}`,
    method: 'get',
    params: { offset },
  })
}
