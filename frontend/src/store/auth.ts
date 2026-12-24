import { defineStore } from 'pinia'
import type { LoginResponse } from '@/api/auth'

const TOKEN_KEY = 'web_admin_token'
const USER_KEY = 'web_admin_user'

interface UserInfo {
  userId: number
  username: string
  nickname: string
}

/**
 * 登录态：token 持久化到 localStorage，页面刷新后由此恢复，避免每次刷新都要重新登录。
 */
export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    userInfo: JSON.parse(localStorage.getItem(USER_KEY) || 'null') as UserInfo | null,
  }),
  actions: {
    setLoginResult(result: LoginResponse) {
      this.token = result.token
      this.userInfo = { userId: result.userId, username: result.username, nickname: result.nickname }
      localStorage.setItem(TOKEN_KEY, result.token)
      localStorage.setItem(USER_KEY, JSON.stringify(this.userInfo))
    },
    clear() {
      this.token = ''
      this.userInfo = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    },
  },
})
