import {fileURLToPath, URL} from 'node:url'
import {defineConfig} from 'vite'
import vue from '@vitejs/plugin-vue'

// 后端 Django 默认监听 8000；dev server 用代理避免每个开发者本机都要单独配 CORS/地址。
export default defineConfig({
    plugins: [vue()],
    resolve: {
        alias: {
            '@': fileURLToPath(new URL('./src', import.meta.url)),
        },
    },
    server: {
        port: 5173,
        fs: {
            // 允许 dev server 读取仓库根目录的共享 i18n 文案源（../i18n/*.yaml）
            allow: ['..'],
        },
        proxy: {
            '/auth': 'http://127.0.0.1:8000',
            '/system': 'http://127.0.0.1:8000',
            '/business': 'http://127.0.0.1:8000',
            '/monitor': 'http://127.0.0.1:8000',
            '/actuator': 'http://127.0.0.1:8000',
        },
    },
})
