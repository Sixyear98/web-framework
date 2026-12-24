import type { SysMenu } from '@/api/menu'

const ICON_MAP: Record<string, string> = {
  system: 'Setting',
  user: 'User',
  role: 'UserFilled',
  menu: 'Menu',
  config: 'Tools',
  dict: 'Collection',
  log: 'Tickets',
  business: 'Briefcase',
  notice: 'Bell',
  monitor: 'Monitor',
  online: 'Connection',
  server: 'Cpu',
  dashboard: 'Odometer',
  release: 'Promotion',
}

export function resolveMenuIcon(icon?: string): string {
  if (!icon) return 'Menu'
  const key = icon.trim().toLowerCase()
  if (ICON_MAP[key]) return ICON_MAP[key]
  return key.charAt(0).toUpperCase() + key.slice(1)
}

export function normalizePath(path?: string): string {
  return (path || '').replace(/^\/+/, '')
}

export function menuRoutePath(menu: SysMenu): string {
  return '/' + normalizePath(menu.path)
}

export function isDirectory(menu: SysMenu): boolean {
  return menu.menuType === 1 && (menu.children?.length ?? 0) > 0
}

export function flattenLeaves(menu: SysMenu, depth = 1): Array<{ menu: SysMenu; depth: number }> {
  const result: Array<{ menu: SysMenu; depth: number }> = []
  const walk = (node: SysMenu, currentDepth: number) => {
    if (node.menuType === 3) return
    if (node.menuType === 2 && node.path) {
      result.push({ menu: node, depth: currentDepth })
      return
    }
    for (const child of node.children || []) {
      walk(child, node === menu ? depth : currentDepth + 1)
    }
  }
  for (const child of menu.children || []) {
    walk(child, depth)
  }
  return result
}

export function menuHasActive(menu: SysMenu, activePath: string): boolean {
  if (menu.menuType === 2 && menu.path) {
    return normalizePath(menu.path) === activePath
  }
  return (menu.children || []).some((child) => menuHasActive(child, activePath))
}
