import {request} from './request'

export interface CaptchaResponse {
    captchaId: string
    image: string
}

export interface LoginRequest {
    username: string
    password: string
    captchaCode: string
    captchaId: string
}

export interface LoginResponse {
    token: string
    userId: number
    username: string
    nickname: string
    roleCodes: string[]
    permissions: string[]
}

export function getCaptcha() {
    return request<CaptchaResponse>({url: '/auth/captcha', method: 'get'})
}

export function login(data: LoginRequest) {
    return request<LoginResponse>({url: '/auth/login', method: 'post', data})
}

export function logout() {
    return request<void>({url: '/auth/logout', method: 'post'})
}
