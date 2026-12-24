import type { RouteRecordRaw } from 'vue-router'
import type { SysMenu } from '@/api/menu'

// Vite 要求动态 import 路径能被静态分析，用 import.meta.glob 一次性收集所有页面组件，
// 再按后端 SysMenu.component 字段（如 "system/user/index"）查表得到对应懒加载函数。
const viewModules = import.meta.glob('../views/**/*.vue')

function resolveComponent(component: string) {
  const key = `../views/${component}.vue`
  const loader = viewModules[key]
  if (!loader) {
    console.error(`未找到菜单 component 对应的视图文件: ${key}`)
    return undefined
  }
  return loader
}

/**
 * 把 /system/menu/routes 返回的菜单树（已过滤为仅含目录/菜单，按钮已被后端剔除）
 * 转换成 Vue Router 的路由记录，挂载到 Layout 之下。
 */
export function buildDynamicRoutes(menus: SysMenu[]): RouteRecordRaw[] {
  const routes: RouteRecordRaw[] = []
  for (const menu of menus) {
    if (menu.menuType === 1) {
      // 目录：本身不对应组件，子菜单展开为同级路由（path 已经是相对/绝对完整路径由后端保证唯一）。
      if (menu.children?.length) {
        routes.push(...buildDynamicRoutes(menu.children))
      }
      continue
    }
    if (menu.menuType !== 2 || !menu.path || !menu.component) {
      continue
    }
    const component = resolveComponent(menu.component)
    if (!component) {
      continue
    }
    routes.push({
      path: menu.path.startsWith('/') ? menu.path.slice(1) : menu.path,
      name: menu.component.replace(/\//g, '-'),
      component,
      meta: { title: menu.menuName, icon: menu.icon },
    })
    if (menu.children?.length) {
      routes.push(...buildDynamicRoutes(menu.children))
    }
  }
  return routes
}
