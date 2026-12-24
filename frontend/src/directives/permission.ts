import type {App, Directive} from 'vue'
import {usePermissionStore} from '@/store/permission'

/**
 * v-permission="'system:user:add'"：元素不满足权限码时直接从 DOM 移除（不是仅隐藏），
 * 用在新增/编辑/删除/导出/导入等按钮上，权限码来自登录响应下发的 permissions 集合。
 */
const permission: Directive<HTMLElement, string> = {
    mounted(el, binding) {
        const store = usePermissionStore()
        if (!store.hasPermission(binding.value)) {
            el.parentNode?.removeChild(el)
        }
    },
}

export function registerDirectives(app: App) {
    app.directive('permission', permission)
}
