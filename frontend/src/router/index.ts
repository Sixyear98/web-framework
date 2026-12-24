import { createRouter, createWebHistory } from 'vue-router'
import { menuRoutes } from '@/api/menu'
import { useAuthStore } from '@/store/auth'
import { usePermissionStore } from '@/store/permission'
import { buildDynamicRoutes } from './dynamic'
import Layout from '@/layout/index.vue'

const LAYOUT_ROUTE_NAME = 'Layout'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: () => import('@/views/login/index.vue') },
    {
      path: '/',
      name: LAYOUT_ROUTE_NAME,
      component: Layout,
      redirect: '/dashboard',
      children: [
        {
          path: 'dashboard',
          name: 'dashboard',
          component: () => import('@/views/dashboard/index.vue'),
          meta: { title: '首页' },
        },
        {
          path: 'dict/data',
          name: 'dict-data',
          component: () => import('@/views/system/dict/data/index.vue'),
          meta: { title: '字典数据' },
        },
      ],
    },
    { path: '/404', name: 'NotFound', component: () => import('@/views/error/404.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/404' },
  ],
})

/**
 * 根据后端 /system/menu/routes 返回的菜单树动态挂载业务路由到 Layout 之下，
 * 只在登录后或应用刷新且尚未生成过时执行一次（见 permission store 的 routesGenerated 标记）。
 */
async function generateDynamicRoutes() {
  const permissionStore = usePermissionStore()
  const menus = await menuRoutes()
  permissionStore.setMenuRoutes(menus)
  const routes = buildDynamicRoutes(menus)
  routes.forEach((route) => router.addRoute(LAYOUT_ROUTE_NAME, route))
  permissionStore.routesGenerated = true
}

router.beforeEach(async (to) => {
  const authStore = useAuthStore()
  if (to.path === '/login') {
    return true
  }
  if (!authStore.token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  const permissionStore = usePermissionStore()
  if (!permissionStore.routesGenerated) {
    // 刷新动态路由页面时，未注册的动态路由会先命中 catch-all 重定向到 /404；
    // 这里取重定向前的原始地址，注册完动态路由后重新导航过去。
    const target = to.redirectedFrom?.fullPath || to.fullPath
    await generateDynamicRoutes()
    return { path: target, replace: true }
  }
  return true
})

export { generateDynamicRoutes }
export default router
