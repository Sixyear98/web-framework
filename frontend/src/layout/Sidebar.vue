<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { SysMenu } from '@/api/menu'
import {
  flattenLeaves,
  isDirectory,
  menuHasActive,
  menuRoutePath,
  normalizePath,
  resolveMenuIcon,
} from './menu'

const props = defineProps<{
  menus: SysMenu[]
  collapsed: boolean
  width: number
}>()

const emit = defineEmits<{
  (e: 'update:collapsed', value: boolean): void
  (e: 'update:width', value: number): void
  (e: 'resizing', value: boolean): void
}>()

const MIN_WIDTH = 200
const MAX_WIDTH = 420
const DEFAULT_WIDTH = 240
const COLLAPSED_WIDTH = 64
const GAP_FALLBACK = 8
const ORDER_KEY = 'web_sidebar_order'

const route = useRoute()
const router = useRouter()

const sideRef = ref<HTMLElement>()
const navRef = ref<HTMLElement>()
const listRef = ref<HTMLElement>()

const activePath = computed(() => normalizePath(route.path))

/* ------------------------------------------------------------------ */
/* 菜单顺序（拖拽排序持久化到 localStorage）                             */
/* ------------------------------------------------------------------ */
const customOrder = ref<number[]>(readOrder())

function readOrder(): number[] {
  try {
    const raw = localStorage.getItem(ORDER_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed.filter((id) => typeof id === 'number') : []
  } catch {
    return []
  }
}

function saveOrder(ids: number[]) {
  customOrder.value = ids
  try {
    localStorage.setItem(ORDER_KEY, JSON.stringify(ids))
  } catch {
    /* ignore quota/private mode */
  }
}

const topMenus = computed(() => props.menus.filter((menu) => menu.menuType !== 3))

const orderedMenus = computed(() => {
  const order = customOrder.value
  if (!order.length) return topMenus.value
  const index = new Map(order.map((id, i) => [id, i]))
  return [...topMenus.value].sort(
    (a, b) => (index.get(a.id!) ?? Number.MAX_SAFE_INTEGER) - (index.get(b.id!) ?? Number.MAX_SAFE_INTEGER),
  )
})

/* ------------------------------------------------------------------ */
/* 手风琴子菜单 & 悬浮二级导航                                           */
/* ------------------------------------------------------------------ */
const openKey = ref<number | null>(null)

interface FlyoutState {
  menu: SysMenu
  top: number
  left: number
}

const flyout = ref<FlyoutState | null>(null)

function leavesOf(menu: SysMenu) {
  return flattenLeaves(menu)
}

function leafStyle(index: number) {
  return { '--i': index } as Record<string, string | number>
}

function isLeafActive(menu: SysMenu) {
  return normalizePath(menu.path) === activePath.value
}

function hasActive(menu: SysMenu) {
  return menuHasActive(menu, activePath.value)
}

function findParentGroup(path: string): SysMenu | undefined {
  return topMenus.value.find((menu) => isDirectory(menu) && menuHasActive(menu, path))
}

function onGroupClick(menu: SysMenu, event: MouseEvent) {
  if (props.collapsed) {
    if (flyout.value?.menu.id === menu.id) {
      closeFlyout()
    } else {
      openFlyout(menu, event)
    }
    return
  }
  flyout.value = null
  openKey.value = openKey.value === menu.id ? null : menu.id!
  scheduleIndicator(360)
}

function openFlyout(menu: SysMenu, event: MouseEvent) {
  closeSettings()
  const target = (event.currentTarget as HTMLElement).closest('.nav-top') as HTMLElement | null
  const rect = target?.getBoundingClientRect()
  const leaves = leavesOf(menu)
  const estimatedHeight = 56 + leaves.length * 42 + 16
  let top = rect ? rect.top - 6 : 72
  top = Math.max(12, Math.min(top, window.innerHeight - estimatedHeight - 12))
  let left = rect ? rect.right + 14 : COLLAPSED_WIDTH + 14
  if (left + 230 > window.innerWidth) {
    left = rect ? Math.max(8, rect.left - 244) : 8
  }
  flyout.value = { menu, top, left }
}

function closeFlyout() {
  flyout.value = null
}

function toggleCollapse() {
  closeFlyout()
  closeSettings()
  emit('update:collapsed', !props.collapsed)
}

/* 底部设置面板 */
const settingsOpen = ref(false)
const settingsStyle = ref<Record<string, string>>({ left: '76px', bottom: '16px' })

function toggleSettings() {
  if (settingsOpen.value) {
    closeSettings()
    return
  }
  closeFlyout()
  const rect = sideRef.value?.getBoundingClientRect()
  const left = (rect ? rect.right : COLLAPSED_WIDTH) + 12
  settingsStyle.value = { left: `${left}px`, bottom: '16px' }
  settingsOpen.value = true
}

function closeSettings() {
  settingsOpen.value = false
}

function onWidthInput(event: Event) {
  emit('update:width', Number((event.target as HTMLInputElement).value))
  scheduleIndicator()
}

function resetOrder() {
  saveOrder([])
  scheduleIndicator(60)
}

function navigate(menu: SysMenu) {
  closeFlyout()
  if (!menu.path) return
  const target = menuRoutePath(menu)
  if (target !== route.path) {
    router.push(target)
  }
}

/* ------------------------------------------------------------------ */
/* 1. 滑动式选中指示器                                                  */
/* ------------------------------------------------------------------ */
const indicator = reactive({ top: 0, height: 0, opacity: 0 })

const indicatorStyle = computed(() => ({
  height: `${indicator.height}px`,
  transform: `translate3d(0, ${indicator.top}px, 0)`,
  opacity: indicator.opacity,
}))

let rafId = 0
let settleTimer: number | undefined
let observer: ResizeObserver | undefined

function findActiveElement(): HTMLElement | null {
  const nav = navRef.value
  if (!nav) return null
  if (props.collapsed) {
    return nav.querySelector<HTMLElement>('.nav-top.is-active > .nav-link')
  }
  const leaf = nav.querySelector<HTMLElement>('.sub-link[data-nav-active="true"]')
  if (leaf) {
    const submenu = leaf.closest('.submenu')
    if (!submenu || submenu.classList.contains('is-open')) return leaf
  }
  return nav.querySelector<HTMLElement>('.nav-top > .nav-link[data-nav-active="true"]')
}

function updateIndicator() {
  const nav = navRef.value
  const el = findActiveElement()
  if (!nav || !el) {
    // 保持上一次位置，仅淡出，避免高亮突兀消失
    indicator.opacity = 0
    return
  }
  const navRect = nav.getBoundingClientRect()
  const rect = el.getBoundingClientRect()
  if (rect.height === 0) {
    indicator.opacity = 0
    return
  }
  indicator.top = rect.top - navRect.top + nav.scrollTop
  indicator.height = rect.height
  indicator.opacity = 1
}

function scheduleIndicator(delay = 0) {
  cancelAnimationFrame(rafId)
  rafId = requestAnimationFrame(() => {
    rafId = requestAnimationFrame(updateIndicator)
  })
  window.clearTimeout(settleTimer)
  if (delay > 0) {
    settleTimer = window.setTimeout(updateIndicator, delay)
  }
}

/* ------------------------------------------------------------------ */
/* 2. 折叠状态变化                                                      */
/* ------------------------------------------------------------------ */
function onCollapsedChange() {
  closeFlyout()
  if (!props.collapsed) {
    const parent = findParentGroup(activePath.value)
    if (parent) openKey.value = parent.id!
    scheduleIndicator(360)
  } else {
    scheduleIndicator()
  }
}

watch(() => props.collapsed, onCollapsedChange)

watch(
  () => props.menus,
  () => {
    const parent = findParentGroup(activePath.value)
    if (parent && !props.collapsed) openKey.value = parent.id!
    scheduleIndicator(360)
  },
  { deep: true },
)

watch(
  () => route.path,
  () => {
    closeFlyout()
    const parent = findParentGroup(activePath.value)
    if (parent) {
      openKey.value = props.collapsed ? openKey.value : parent.id!
    }
    nextTick(() => scheduleIndicator(360))
  },
)

/* ------------------------------------------------------------------ */
/* 5. 可调整宽度侧边栏                                                  */
/* ------------------------------------------------------------------ */
const resizing = ref(false)
let resizeStartX = 0
let resizeStartWidth = 0

function onResizeDown(event: PointerEvent) {
  if (event.button !== 0 && event.pointerType === 'mouse') return
  event.preventDefault()
  event.stopPropagation()
  closeFlyout()
  closeSettings()
  if (props.collapsed) {
    emit('update:collapsed', false)
  }
  resizing.value = true
  emit('resizing', true)
  resizeStartX = event.clientX
  resizeStartWidth = Math.max(props.width, MIN_WIDTH)
  window.addEventListener('pointermove', onResizeMove)
  window.addEventListener('pointerup', onResizeUp)
  window.addEventListener('pointercancel', onResizeUp)
  document.body.classList.add('sidebar-resizing')
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
}

function onResizeMove(event: PointerEvent) {
  const next = Math.min(MAX_WIDTH, Math.max(MIN_WIDTH, resizeStartWidth + (event.clientX - resizeStartX)))
  emit('update:width', Math.round(next))
  scheduleIndicator()
}

function onResizeUp() {
  resizing.value = false
  emit('resizing', false)
  window.removeEventListener('pointermove', onResizeMove)
  window.removeEventListener('pointerup', onResizeUp)
  window.removeEventListener('pointercancel', onResizeUp)
  document.body.classList.remove('sidebar-resizing')
  document.body.style.cursor = ''
  document.body.style.userSelect = ''
  scheduleIndicator(200)
}

function resetWidth() {
  emit('update:width', DEFAULT_WIDTH)
  scheduleIndicator(200)
}

/* ------------------------------------------------------------------ */
/* 6. 菜单拖拽排序                                                      */
/* ------------------------------------------------------------------ */
interface DragState {
  menu: SysMenu
  from: number
  target: number
  height: number
  gap: number
  step: number
  left: number
  width: number
  itemTop: number
  offsetY: number
  centers: number[]
  pointerY: number
}

const dragState = ref<DragState | null>(null)
const shifts = reactive<Record<number, number>>({})
const ghostY = ref(0)
const ghostSettling = ref(false)
const dragPrepping = ref(false)
let dragCommitTimer: number | undefined

function clearShifts() {
  for (const key of Object.keys(shifts)) {
    delete shifts[Number(key)]
  }
}

function topStyle(menu: SysMenu) {
  const shift = menu.id !== undefined ? shifts[menu.id] : undefined
  if (!shift) return undefined
  return { transform: `translate3d(0, ${shift}px, 0)` }
}

const ghostStyle = computed(() => {
  const state = dragState.value
  if (!state) return undefined
  return {
    left: `${state.left}px`,
    top: `${ghostY.value}px`,
    width: `${state.width}px`,
    transform: ghostSettling.value ? 'rotate(0deg) scale(1)' : 'rotate(1deg) scale(1.02)',
  }
})

async function startDrag(event: PointerEvent, menu: SysMenu, index: number) {
  if (event.button !== 0 && event.pointerType === 'mouse') return
  const list = listRef.value
  if (!list || !menu.id) return
  event.preventDefault()
  event.stopPropagation()
  closeFlyout()

  // 拖拽开始时立即收起展开的子菜单（临时禁用过渡），保证各顶层项高度一致、占位自然
  dragPrepping.value = true
  openKey.value = null
  await nextTick()
  if (!listRef.value) {
    dragPrepping.value = false
    return
  }
  const activeList = listRef.value
  const items = Array.from(activeList.querySelectorAll<HTMLElement>(':scope > .nav-top'))
  const el = items[index]
  if (!el) {
    dragPrepping.value = false
    return
  }

  const rect = el.getBoundingClientRect()
  const gap =
    items.length > 1
      ? Math.max(0, items[1].offsetTop - (items[0].offsetTop + items[0].offsetHeight))
      : GAP_FALLBACK
  const centers = items.map((item) => {
    const r = item.getBoundingClientRect()
    return r.top + r.height / 2
  })
  const height = rect.height
  const offsetY = event.clientY - rect.top
  clearShifts()
  dragState.value = {
    menu,
    from: index,
    target: index,
    height,
    gap,
    step: height + gap,
    left: rect.left,
    width: rect.width,
    itemTop: rect.top,
    offsetY,
    centers,
    pointerY: event.clientY,
  }
  dragPrepping.value = false
  ghostY.value = rect.top
  ghostSettling.value = false
  document.body.classList.add('sidebar-dragging')
  window.addEventListener('pointermove', onDragMove)
  window.addEventListener('pointerup', onDragEnd)
  window.addEventListener('pointercancel', onDragEnd)
}

function onDragMove(event: PointerEvent) {
  const state = dragState.value
  if (!state) return
  event.preventDefault()
  state.pointerY = event.clientY
  ghostY.value = event.clientY - state.offsetY

  const count = orderedMenus.value.length
  let target = state.target
  while (target < count - 1 && event.clientY >= state.centers[target + 1]) target++
  while (target > 0 && event.clientY <= state.centers[target - 1]) target--
  if (target === state.target) return

  state.target = target
  const step = state.step
  orderedMenus.value.forEach((menu, i) => {
    if (!menu.id) return
    let shift = 0
    if (state.from < target && i > state.from && i <= target) shift = -step
    else if (state.from > target && i >= target && i < state.from) shift = step
    if (shift) shifts[menu.id] = shift
    else delete shifts[menu.id]
  })
}

function onDragEnd() {
  const state = dragState.value
  if (!state) return
  window.removeEventListener('pointermove', onDragMove)
  window.removeEventListener('pointerup', onDragEnd)
  window.removeEventListener('pointercancel', onDragEnd)
  document.body.classList.remove('sidebar-dragging')

  const destinationTop = state.itemTop + (state.target - state.from) * state.step
  ghostSettling.value = true
  ghostY.value = destinationTop
  window.clearTimeout(dragCommitTimer)
  dragCommitTimer = window.setTimeout(() => {
    commitDrag(state)
  }, 230)
}

function commitDrag(state: DragState) {
  const ids = orderedMenus.value.map((menu) => menu.id!).filter((id) => id !== undefined)
  const [moved] = ids.splice(state.from, 1)
  if (moved !== undefined && state.target !== state.from) {
    ids.splice(state.target, 0, moved)
    saveOrder(ids)
  }
  clearShifts()
  dragState.value = null
  ghostSettling.value = false
  nextTick(() => scheduleIndicator(60))
}

/* ------------------------------------------------------------------ */
/* 生命周期                                                             */
/* ------------------------------------------------------------------ */
function onDocumentPointerDown(event: PointerEvent) {
  const target = event.target as HTMLElement | null
  if (!target) return
  if (flyout.value && !target.closest('.sidebar-flyout') && !target.closest('[data-has-children="true"]')) {
    closeFlyout()
  }
  if (
    settingsOpen.value &&
    !target.closest('.sidebar-settings') &&
    !target.closest('[data-settings-trigger="true"]')
  ) {
    closeSettings()
  }
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    closeFlyout()
    closeSettings()
  }
}

function onNavScroll() {
  if (flyout.value) closeFlyout()
}

onMounted(() => {
  const parent = findParentGroup(activePath.value)
  if (parent && !props.collapsed) openKey.value = parent.id!
  nextTick(() => scheduleIndicator(360))
  document.addEventListener('pointerdown', onDocumentPointerDown, true)
  document.addEventListener('keydown', onKeydown)
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(() => scheduleIndicator())
    if (navRef.value) observer.observe(navRef.value)
    if (listRef.value) observer.observe(listRef.value)
  }
})

onBeforeUnmount(() => {
  cancelAnimationFrame(rafId)
  window.clearTimeout(settleTimer)
  window.clearTimeout(dragCommitTimer)
  observer?.disconnect()
  document.removeEventListener('pointerdown', onDocumentPointerDown, true)
  document.removeEventListener('keydown', onKeydown)
  window.removeEventListener('pointermove', onResizeMove)
  window.removeEventListener('pointerup', onResizeUp)
  window.removeEventListener('pointercancel', onResizeUp)
  window.removeEventListener('pointermove', onDragMove)
  window.removeEventListener('pointerup', onDragEnd)
  window.removeEventListener('pointercancel', onDragEnd)
  document.body.classList.remove('sidebar-resizing', 'sidebar-dragging')
  document.body.style.cursor = ''
  document.body.style.userSelect = ''
})
</script>

<template>
  <aside
    ref="sideRef"
    class="sidebar"
    :class="{ 'is-collapsed': collapsed, 'is-resizing': resizing, 'is-drag-prepping': dragPrepping }"
  >
    <div class="brand">
      <div class="brand-mark" aria-hidden="true">
        <span class="brand-mark__dot"></span>
        <span class="brand-mark__bar"></span>
      </div>
      <div class="brand-text">
        <strong>后台管理</strong>
        <small>RACK CONSOLE</small>
      </div>
    </div>

    <nav ref="navRef" class="nav-scroll" aria-label="主导航" @scroll.passive="onNavScroll">
      <div class="nav-indicator" :style="indicatorStyle"></div>
      <div ref="listRef" class="nav-list">
        <div
          v-for="(menu, index) in orderedMenus"
          :key="menu.id"
          class="nav-top"
          :class="{
            'is-active': hasActive(menu),
            'is-open': openKey === menu.id,
            'is-drag-origin': dragState?.menu.id === menu.id,
            'is-directory': isDirectory(menu),
          }"
          :style="topStyle(menu)"
        >
          <template v-if="isDirectory(menu)">
            <button
              type="button"
              class="nav-link nav-link--group"
              :data-label="menu.menuName"
              data-has-children="true"
              :aria-expanded="!collapsed && openKey === menu.id"
              @click="onGroupClick(menu, $event)"
            >
              <span class="nav-icon">
                <el-icon><component :is="resolveMenuIcon(menu.icon)" /></el-icon>
              </span>
              <span class="nav-label">{{ menu.menuName }}</span>
              <span class="nav-chevron" aria-hidden="true">
                <el-icon><ArrowRight /></el-icon>
              </span>
            </button>
            <span
              class="nav-grip"
              title="拖拽排序"
              @pointerdown.stop="startDrag($event, menu, index)"
              @click.stop
            >
              <el-icon><Rank /></el-icon>
            </span>
            <div class="submenu" :class="{ 'is-open': !collapsed && openKey === menu.id }">
              <div class="submenu-inner">
                <a
                  v-for="(leaf, leafIndex) in leavesOf(menu)"
                  :key="leaf.menu.id"
                  class="sub-link"
                  :class="{ 'is-active': isLeafActive(leaf.menu), 'is-nested': leaf.depth > 1 }"
                  :style="leafStyle(leafIndex)"
                  :data-nav-active="isLeafActive(leaf.menu) ? 'true' : undefined"
                  href="javascript:void(0)"
                  @click.prevent="navigate(leaf.menu)"
                >
                  <span class="sub-rail"></span>
                  <span class="nav-icon sub-icon">
                    <el-icon><component :is="resolveMenuIcon(leaf.menu.icon)" /></el-icon>
                  </span>
                  <span class="nav-label">{{ leaf.menu.menuName }}</span>
                </a>
              </div>
            </div>
          </template>

          <template v-else>
            <a
              class="nav-link"
              :class="{ 'is-active': isLeafActive(menu) }"
              :data-label="menu.menuName"
              :data-nav-active="isLeafActive(menu) ? 'true' : undefined"
              href="javascript:void(0)"
              @click.prevent="navigate(menu)"
            >
              <span class="nav-icon">
                <el-icon><component :is="resolveMenuIcon(menu.icon)" /></el-icon>
              </span>
              <span class="nav-label">{{ menu.menuName }}</span>
            </a>
            <span
              class="nav-grip"
              title="拖拽排序"
              @pointerdown.stop="startDrag($event, menu, index)"
              @click.stop
            >
              <el-icon><Rank /></el-icon>
            </span>
          </template>
        </div>
      </div>
    </nav>

    <div class="sidebar-footer">
      <button
        type="button"
        class="footer-btn footer-btn--collapse"
        :aria-label="collapsed ? '展开侧边栏' : '收起侧边栏'"
        :title="collapsed ? '展开侧边栏' : '收起侧边栏'"
        @click="toggleCollapse"
      >
        <el-icon><component :is="collapsed ? 'Expand' : 'Fold'" /></el-icon>
      </button>
      <button
        type="button"
        class="footer-btn footer-btn--settings"
        :class="{ 'is-active': settingsOpen }"
        aria-label="设置"
        title="设置"
        data-settings-trigger="true"
        @click.stop="toggleSettings"
      >
        <el-icon><Setting /></el-icon>
      </button>
    </div>

    <div
      class="resize-handle"
      title="拖动调整宽度，双击重置"
      @pointerdown="onResizeDown"
      @dblclick="resetWidth"
    >
      <span></span>
    </div>
  </aside>

  <Teleport to="body">
    <Transition name="flyout">
      <div
        v-if="flyout"
        class="sidebar-flyout"
        :style="{ top: `${flyout.top}px`, left: `${flyout.left}px` }"
        @pointerdown.stop
      >
        <div class="flyout-head">
          <span class="flyout-icon">
            <el-icon><component :is="resolveMenuIcon(flyout.menu.icon)" /></el-icon>
          </span>
          <span>{{ flyout.menu.menuName }}</span>
        </div>
        <div class="flyout-list">
          <a
            v-for="leaf in leavesOf(flyout.menu)"
            :key="leaf.menu.id"
            class="flyout-item"
            :class="{ 'is-active': isLeafActive(leaf.menu) }"
            href="javascript:void(0)"
            @click.prevent="navigate(leaf.menu)"
          >
            <span class="flyout-icon">
              <el-icon><component :is="resolveMenuIcon(leaf.menu.icon)" /></el-icon>
            </span>
            <span class="flyout-label">{{ leaf.menu.menuName }}</span>
            <el-icon v-if="isLeafActive(leaf.menu)" class="flyout-check"><Check /></el-icon>
          </a>
        </div>
      </div>
    </Transition>

    <Transition name="flyout">
      <div
        v-if="settingsOpen"
        class="sidebar-settings"
        :style="settingsStyle"
        @pointerdown.stop
      >
        <div class="settings-head">
          <span class="settings-head__icon">
            <el-icon><Setting /></el-icon>
          </span>
          <span>界面设置</span>
        </div>

        <div class="settings-section">
          <div class="settings-row">
            <span class="settings-label">侧边栏宽度</span>
            <span class="settings-value">{{ width }}px</span>
          </div>
          <input
            class="settings-range"
            type="range"
            :min="MIN_WIDTH"
            :max="MAX_WIDTH"
            :value="width"
            :disabled="collapsed"
            aria-label="侧边栏宽度"
            @input="onWidthInput"
          />
          <div class="settings-hint-row">
            <span class="settings-hint">{{ collapsed ? '展开侧边栏后可调整宽度' : '也可拖动侧边栏右侧边缘' }}</span>
            <button type="button" class="settings-link" :disabled="collapsed" @click="resetWidth">重置</button>
          </div>
        </div>

        <div class="settings-divider"></div>

        <div class="settings-section">
          <div class="settings-row">
            <span class="settings-label">菜单排序</span>
          </div>
          <div class="settings-hint-row">
            <span class="settings-hint">按住菜单右侧 ⠿ 拖动即可排序</span>
            <button type="button" class="settings-link" @click="resetOrder">恢复默认</button>
          </div>
        </div>

        <div class="settings-divider"></div>

        <div class="settings-section">
          <button type="button" class="settings-action" @click="toggleCollapse">
            <span class="settings-action__icon">
              <el-icon><component :is="collapsed ? 'Expand' : 'Fold'" /></el-icon>
            </span>
            <span>{{ collapsed ? '展开侧边栏' : '收起侧边栏' }}</span>
          </button>
        </div>
      </div>
    </Transition>

    <div
      v-if="dragState"
      class="drag-ghost"
      :class="{ 'is-settling': ghostSettling }"
      :style="ghostStyle"
    >
      <span class="nav-icon">
        <el-icon><component :is="resolveMenuIcon(dragState.menu.icon)" /></el-icon>
      </span>
      <span class="ghost-label">{{ dragState.menu.menuName }}</span>
      <span class="ghost-dots"><i></i><i></i><i></i></span>
    </div>
  </Teleport>
</template>

<style scoped>
.sidebar {
  position: relative;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  width: var(--sidebar-width, 240px);
  height: 100vh;
  background:
    radial-gradient(120% 80% at 0% 0%, rgba(224, 147, 46, 0.14), transparent 48%),
    linear-gradient(180deg, #1a2330 0%, #141b25 55%, #111821 100%);
  color: var(--rack-on-rail-strong);
  border-right: 1px solid rgba(255, 255, 255, 0.07);
  box-shadow: 8px 0 32px rgba(15, 20, 28, 0.16);
  box-sizing: border-box;
  user-select: none;
  overflow: visible;
  transition: width 0.34s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 64px;
  padding: 0 16px;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  transition: padding 0.32s cubic-bezier(0.22, 0.61, 0.36, 1), gap 0.32s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.brand-mark {
  position: relative;
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  border-radius: 11px;
  background: linear-gradient(145deg, #f0b25c 0%, #d9851f 100%);
  box-shadow: 0 6px 18px rgba(224, 147, 46, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.35);
  display: flex;
  align-items: center;
  justify-content: center;
}

.brand-mark__dot {
  position: absolute;
  top: 9px;
  left: 9px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #1c2531;
}

.brand-mark__bar {
  position: absolute;
  right: 8px;
  bottom: 8px;
  width: 14px;
  height: 4px;
  border-radius: 2px;
  background: #1c2531;
}

.brand-text {
  display: flex;
  flex-direction: column;
  gap: 1px;
  max-width: 150px;
  overflow: hidden;
  white-space: nowrap;
  transition: opacity 0.24s ease, transform 0.28s cubic-bezier(0.22, 0.61, 0.36, 1), max-width 0.32s ease;
}

.brand-text strong {
  font-size: 15px;
  letter-spacing: 0.02em;
  color: #fff;
}

.brand-text small {
  font-family: var(--font-mono);
  font-size: 9.5px;
  letter-spacing: 0.16em;
  color: var(--rack-on-rail-faint);
}

.sidebar.is-collapsed .brand {
  padding: 0;
  justify-content: center;
  gap: 0;
}

.sidebar.is-collapsed .brand-text {
  opacity: 0;
  max-width: 0;
  transform: translateX(-8px);
}

/* --------------------------- 导航列表 --------------------------- */
.nav-scroll {
  position: relative;
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 10px 0;
  scrollbar-width: thin;
  scrollbar-color: rgba(255, 255, 255, 0.14) transparent;
}

.nav-scroll::-webkit-scrollbar {
  width: 4px;
}

.nav-scroll::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.14);
  border-radius: 4px;
}

.nav-list {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 0 10px;
  transition: padding 0.32s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.sidebar.is-collapsed .nav-list {
  padding: 0 10px;
}

.nav-indicator {
  position: absolute;
  top: 0;
  left: 10px;
  right: 10px;
  height: 0;
  border-radius: 12px;
  background: linear-gradient(90deg, rgba(224, 147, 46, 0.26) 0%, rgba(224, 147, 46, 0.1) 100%);
  border: 1px solid rgba(224, 147, 46, 0.32);
  box-shadow: 0 8px 22px -10px rgba(224, 147, 46, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.06);
  pointer-events: none;
  z-index: 0;
  opacity: 0;
  transition:
    transform 0.34s cubic-bezier(0.22, 0.61, 0.36, 1),
    height 0.3s cubic-bezier(0.22, 0.61, 0.36, 1),
    opacity 0.26s ease;
  will-change: transform, height;
}

.nav-indicator::before {
  content: '';
  position: absolute;
  left: -1px;
  top: 10px;
  bottom: 10px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: linear-gradient(180deg, #f5c27a, var(--rack-signal));
  box-shadow: 0 0 12px rgba(224, 147, 46, 0.75);
}

.nav-top {
  position: relative;
  z-index: 1;
  border-radius: 12px;
  transition: transform 0.22s cubic-bezier(0.22, 0.61, 0.36, 1);
  will-change: transform;
}

.nav-top.is-drag-origin {
  opacity: 0.22;
}

.sidebar.is-drag-prepping .submenu,
.sidebar.is-drag-prepping .sub-link,
.sidebar.is-drag-prepping .nav-top {
  transition: none !important;
}

.nav-top.is-drag-origin .nav-link {
  border: 1px dashed rgba(255, 255, 255, 0.28);
  background: rgba(255, 255, 255, 0.02);
}

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  height: 44px;
  padding: 0 12px;
  box-sizing: border-box;
  border: 1px solid transparent;
  border-radius: 12px;
  background: transparent;
  color: var(--rack-on-rail-strong);
  font-family: inherit;
  font-size: 14px;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
  outline: none;
  transition:
    background 0.18s ease,
    color 0.18s ease,
    border-color 0.18s ease,
    padding 0.32s cubic-bezier(0.22, 0.61, 0.36, 1),
    gap 0.32s cubic-bezier(0.22, 0.61, 0.36, 1),
    justify-content 0.32s ease;
}

.nav-link:hover {
  background: rgba(255, 255, 255, 0.065);
  color: #fff;
}

.nav-link:focus-visible {
  outline: 2px solid rgba(224, 147, 46, 0.65);
  outline-offset: 2px;
}

.nav-top.is-active > .nav-link,
.nav-link.is-active {
  color: #fff;
}

.nav-top.is-active > .nav-link .nav-icon,
.nav-link.is-active .nav-icon {
  color: #f5c27a;
}

.nav-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  font-size: 17px;
  color: rgba(255, 255, 255, 0.62);
  transition: color 0.18s ease, transform 0.18s ease;
}

.nav-link:hover .nav-icon {
  color: #fff;
  transform: translateY(-1px);
}

.nav-label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  transition: opacity 0.22s ease, transform 0.28s cubic-bezier(0.22, 0.61, 0.36, 1), max-width 0.32s ease;
  max-width: 200px;
}

.nav-chevron {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  font-size: 12px;
  color: var(--rack-on-rail-faint);
  transition: transform 0.3s cubic-bezier(0.22, 0.61, 0.36, 1), opacity 0.22s ease, max-width 0.32s ease;
  max-width: 16px;
}

.nav-top.is-open > .nav-link--group .nav-chevron {
  transform: rotate(90deg);
  color: #f5c27a;
}

/* 折叠：文字退场、图标居中 */
.sidebar.is-collapsed .nav-link {
  justify-content: center;
  gap: 0;
  padding: 0;
}

.sidebar.is-collapsed .nav-label {
  opacity: 0;
  max-width: 0;
  transform: translateX(-8px);
}

.sidebar.is-collapsed .nav-chevron {
  opacity: 0;
  max-width: 0;
  width: 0;
  overflow: hidden;
}

/* 折叠态悬停提示 */
.sidebar.is-collapsed .nav-link::after {
  content: attr(data-label);
  position: absolute;
  left: calc(100% + 12px);
  top: 50%;
  transform: translateY(-50%) translateX(-6px);
  padding: 6px 10px;
  border-radius: 8px;
  background: rgba(20, 27, 37, 0.94);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
  color: #fff;
  font-size: 12px;
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.16s ease, transform 0.18s ease;
  z-index: 40;
}

.sidebar.is-collapsed .nav-link:hover::after {
  opacity: 1;
  transform: translateY(-50%) translateX(0);
}

/* 拖拽把手 */
.nav-grip {
  position: absolute;
  top: 50%;
  right: 4px;
  transform: translateY(-50%);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 28px;
  border-radius: 7px;
  color: rgba(255, 255, 255, 0.38);
  font-size: 13px;
  cursor: grab;
  opacity: 0;
  touch-action: none;
  transition: opacity 0.16s ease, background 0.16s ease, color 0.16s ease;
  z-index: 3;
}

.nav-top:hover .nav-grip {
  opacity: 1;
}

.nav-grip:hover {
  background: rgba(255, 255, 255, 0.1);
  color: #f5c27a;
}

.nav-grip:active {
  cursor: grabbing;
}

.sidebar.is-collapsed .nav-grip {
  right: 1px;
  width: 14px;
  height: 20px;
  font-size: 11px;
}

/* --------------------------- 底部操作栏 --------------------------- */
.sidebar-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-shrink: 0;
  padding: 10px 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.07);
  background: rgba(10, 15, 22, 0.28);
  transition: padding 0.32s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.sidebar.is-collapsed .sidebar-footer {
  flex-direction: column;
  justify-content: center;
  gap: 8px;
  padding: 10px 0;
}

.sidebar.is-collapsed .footer-btn--settings {
  order: 1;
}

.sidebar.is-collapsed .footer-btn--collapse {
  order: 2;
}

.footer-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  border: 1px solid rgba(255, 255, 255, 0.09);
  background: rgba(255, 255, 255, 0.04);
  color: rgba(255, 255, 255, 0.68);
  font-size: 17px;
  cursor: pointer;
  transition:
    background 0.18s ease,
    color 0.18s ease,
    border-color 0.18s ease,
    transform 0.18s ease,
    box-shadow 0.18s ease;
}

.footer-btn:hover {
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.18);
  color: #fff;
  transform: translateY(-1px);
}

.footer-btn--collapse:hover {
  color: #f5c27a;
  border-color: rgba(224, 147, 46, 0.42);
}

.footer-btn.is-active {
  background: linear-gradient(135deg, rgba(224, 147, 46, 0.28), rgba(224, 147, 46, 0.1));
  border-color: rgba(224, 147, 46, 0.5);
  color: #f5c27a;
  box-shadow: 0 8px 20px -10px rgba(224, 147, 46, 0.55);
}

/* --------------------------- 设置面板 --------------------------- */
.sidebar-settings {
  position: fixed;
  width: 252px;
  padding: 14px;
  box-sizing: border-box;
  border-radius: 16px;
  background: rgba(24, 32, 44, 0.9);
  border: 1px solid rgba(255, 255, 255, 0.11);
  box-shadow: 0 24px 60px rgba(8, 12, 18, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(20px) saturate(150%);
  -webkit-backdrop-filter: blur(20px) saturate(150%);
  color: #fff;
  transform-origin: left bottom;
  z-index: 3100;
}

.sidebar-settings::before {
  content: '';
  position: absolute;
  left: -6px;
  bottom: 22px;
  width: 12px;
  height: 12px;
  background: rgba(24, 32, 44, 0.9);
  border-left: 1px solid rgba(255, 255, 255, 0.11);
  border-bottom: 1px solid rgba(255, 255, 255, 0.11);
  transform: rotate(45deg);
}

.settings-head {
  display: flex;
  align-items: center;
  gap: 9px;
  padding-bottom: 10px;
  margin-bottom: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.settings-head__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 7px;
  background: rgba(224, 147, 46, 0.2);
  color: #f5c27a;
  font-size: 13px;
}

.settings-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.settings-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.settings-label {
  font-size: 12.5px;
  color: rgba(255, 255, 255, 0.82);
}

.settings-value {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: #f5c27a;
}

.settings-range {
  width: 100%;
  height: 4px;
  margin: 2px 0;
  accent-color: var(--rack-signal);
  cursor: pointer;
}

.settings-range:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.settings-hint-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.settings-hint {
  font-size: 11px;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.42);
}

.settings-link {
  flex-shrink: 0;
  padding: 2px 6px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #f5c27a;
  font-family: inherit;
  font-size: 11.5px;
  cursor: pointer;
  transition: background 0.16s ease, color 0.16s ease;
}

.settings-link:hover:not(:disabled) {
  background: rgba(224, 147, 46, 0.16);
}

.settings-link:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.settings-divider {
  height: 1px;
  margin: 12px 0;
  background: rgba(255, 255, 255, 0.07);
}

.settings-action {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 100%;
  height: 36px;
  padding: 0 10px;
  border-radius: 10px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.04);
  color: rgba(255, 255, 255, 0.78);
  font-family: inherit;
  font-size: 12.5px;
  cursor: pointer;
  transition: background 0.16s ease, border-color 0.16s ease, color 0.16s ease;
}

.settings-action:hover {
  background: rgba(255, 255, 255, 0.09);
  border-color: rgba(224, 147, 46, 0.36);
  color: #fff;
}

.settings-action__icon {
  display: inline-flex;
  color: #f5c27a;
  font-size: 14px;
}

/* --------------------------- 子菜单 --------------------------- */
.submenu {
  display: grid;
  grid-template-rows: 0fr;
  opacity: 0;
  transition:
    grid-template-rows 0.34s cubic-bezier(0.22, 0.61, 0.36, 1),
    opacity 0.24s ease;
}

.submenu.is-open {
  grid-template-rows: 1fr;
  opacity: 1;
}

.submenu-inner {
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0 0 0 0;
}

.submenu.is-open .submenu-inner {
  padding-top: 4px;
  padding-bottom: 4px;
}

.sub-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: 9px;
  height: 38px;
  margin-left: 19px;
  padding: 0 12px 0 15px;
  box-sizing: border-box;
  border-radius: 10px;
  color: rgba(255, 255, 255, 0.62);
  font-size: 13px;
  text-decoration: none;
  opacity: 0;
  transform: translateY(-6px);
  transition:
    background 0.16s ease,
    color 0.16s ease,
    opacity 0.26s ease,
    transform 0.3s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.submenu.is-open .sub-link {
  opacity: 1;
  transform: translateY(0);
  transition-delay: calc(var(--i, 0) * 38ms);
}

.sub-link:hover {
  background: rgba(255, 255, 255, 0.06);
  color: #fff;
}

.sub-link.is-active {
  color: #fff;
}

.sub-link.is-active .sub-icon {
  color: #f5c27a;
}

.sub-rail {
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 1px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 1px;
}

.sub-link.is-active .sub-rail {
  background: linear-gradient(180deg, #f5c27a, var(--rack-signal));
  box-shadow: 0 0 8px rgba(224, 147, 46, 0.7);
}

.sub-icon {
  width: 16px;
  height: 16px;
  font-size: 13px;
}

.sub-link .nav-label {
  font-size: 13px;
}

.sub-link.is-nested {
  margin-left: 32px;
}

.sidebar.is-collapsed .submenu {
  opacity: 0;
  pointer-events: none;
}

.sidebar.is-collapsed .sub-link {
  opacity: 0;
}

/* --------------------------- 宽度调整把手 --------------------------- */
.resize-handle {
  position: absolute;
  top: 0;
  right: -4px;
  bottom: 0;
  width: 8px;
  cursor: col-resize;
  touch-action: none;
  z-index: 20;
}

.resize-handle span {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 3px;
  width: 2px;
  border-radius: 2px;
  background: transparent;
  transition: background 0.18s ease, box-shadow 0.18s ease;
}

.resize-handle:hover span,
.sidebar.is-resizing .resize-handle span {
  background: linear-gradient(180deg, rgba(245, 194, 122, 0.9), rgba(224, 147, 46, 0.9));
  box-shadow: 0 0 14px rgba(224, 147, 46, 0.65);
}

/* --------------------------- 悬浮二级导航 --------------------------- */
.sidebar-flyout {
  position: fixed;
  min-width: 212px;
  max-width: 260px;
  padding: 10px;
  box-sizing: border-box;
  border-radius: 16px;
  background: rgba(24, 32, 44, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.11);
  box-shadow: 0 24px 60px rgba(8, 12, 18, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(20px) saturate(150%);
  -webkit-backdrop-filter: blur(20px) saturate(150%);
  z-index: 3000;
  transform-origin: left center;
}

.sidebar-flyout::before {
  content: '';
  position: absolute;
  left: -6px;
  top: 24px;
  width: 12px;
  height: 12px;
  background: rgba(24, 32, 44, 0.88);
  border-left: 1px solid rgba(255, 255, 255, 0.11);
  border-bottom: 1px solid rgba(255, 255, 255, 0.11);
  transform: rotate(45deg);
}

.flyout-head {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 6px 8px 10px;
  margin-bottom: 6px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.flyout-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  color: #f5c27a;
  font-size: 15px;
}

.flyout-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.flyout-item {
  display: flex;
  align-items: center;
  gap: 9px;
  height: 38px;
  padding: 0 10px;
  border-radius: 10px;
  color: rgba(255, 255, 255, 0.72);
  font-size: 13px;
  text-decoration: none;
  transition: background 0.16s ease, color 0.16s ease, transform 0.16s ease;
}

.flyout-item:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #fff;
  transform: translateX(2px);
}

.flyout-item.is-active {
  background: linear-gradient(90deg, rgba(224, 147, 46, 0.24), rgba(224, 147, 46, 0.08));
  border: 1px solid rgba(224, 147, 46, 0.34);
  color: #fff;
}

.flyout-item.is-active .flyout-icon {
  color: #f5c27a;
}

.flyout-label {
  flex: 1;
}

.flyout-check {
  font-size: 13px;
  color: #f5c27a;
}

.flyout-enter-active,
.flyout-leave-active {
  transition: opacity 0.18s ease, transform 0.22s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.flyout-enter-from,
.flyout-leave-to {
  opacity: 0;
  transform: translateX(-8px) scale(0.96);
}

/* --------------------------- 拖拽幽灵元素 --------------------------- */
.drag-ghost {
  position: fixed;
  z-index: 4000;
  display: flex;
  align-items: center;
  gap: 10px;
  height: 44px;
  padding: 0 12px;
  box-sizing: border-box;
  border-radius: 12px;
  background: linear-gradient(135deg, rgba(40, 53, 70, 0.96), rgba(27, 37, 51, 0.96));
  border: 1px solid rgba(245, 194, 122, 0.5);
  box-shadow: 0 18px 42px rgba(4, 8, 13, 0.55), 0 0 0 1px rgba(255, 255, 255, 0.04) inset;
  color: #fff;
  font-size: 14px;
  pointer-events: none;
  transition: transform 0.18s ease;
  will-change: top, transform;
}

.drag-ghost.is-settling {
  transition:
    top 0.23s cubic-bezier(0.22, 0.61, 0.36, 1),
    transform 0.23s cubic-bezier(0.22, 0.61, 0.36, 1),
    opacity 0.23s ease;
}

.drag-ghost .nav-icon {
  color: #f5c27a;
}

.ghost-label {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ghost-dots {
  display: inline-flex;
  flex-direction: column;
  gap: 2px;
}

.ghost-dots i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.45);
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .brand,
  .brand-text,
  .nav-link,
  .nav-label,
  .nav-chevron,
  .nav-indicator,
  .nav-top,
  .submenu,
  .sub-link,
  .sidebar-flyout,
  .sidebar-settings,
  .footer-btn,
  .drag-ghost {
    transition-duration: 0.01ms !important;
    transition-delay: 0ms !important;
  }
}
</style>
