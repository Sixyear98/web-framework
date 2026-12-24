# frontend

配套的后台管理系统前端（Vue 3 + TypeScript + Element Plus + Vite），对接 `../backend` 的 Django 服务，是纯 npm 工程。

## 环境要求

- Node.js 18+（本项目在 Node v26 下验证）
- npm（不使用 pnpm/yarn）

## 开发

```bash
npm install
npm run dev
```

默认监听 `http://localhost:5173`，通过 `vite.config.ts` 的 dev server proxy 把 `/auth`、`/system`、`/business`、`/monitor`、`/actuator` 请求转发到 Django 后端 `http://127.0.0.1:8000`。若后端跑在别的地址，改 `vite.config.ts` 里的 `proxy` 目标，或在 `.env.development` 里设置 `VITE_API_BASE_URL` 直连后端（此时后端 CORS 已放开，可跳过 proxy）。

## 构建

```bash
npm run build
```

产出静态文件到 `dist/`，交给独立的 Nginx/静态文件服务器托管。生产环境需要反向代理把 `/auth`、`/system`、`/business`、`/monitor`、`/actuator` 转发到 Django 后端（本仓库不提供 Nginx 配置文件，需要按实际部署环境配置）。若后端地址在编译期已知且固定，可在 `.env.production` 设置 `VITE_API_BASE_URL` 后再构建。

## 默认账号

与 `../sql/schema.sql` 种子数据一致：

- 账号：`admin`
- 密码：`admin123`

## 功能范围

覆盖 Django 后端已实现的全部接口：登录/验证码、用户管理、角色管理（角色类型默认权限 + 菜单树授权 + 权限点开启/屏蔽）、菜单管理、参数配置、字典管理、操作日志、公告管理（含 Excel 导入导出）、在线用户监控、服务器监控、后台发布（分支选择 + 发布进度 + 实时日志）。
侧边栏支持滑动选中指示器、平滑折叠、手风琴子菜单、收起态悬浮二级导航、可拖拽宽度与菜单拖拽排序；菜单与按钮级权限均由登录时下发的角色码/权限码动态生成（`/system/menu/routes` + `v-permission` 指令），不在前端硬编码路由表。
共享文案源位于仓库根目录 `../i18n/*.yaml`。

## 目录说明

- `src/api/`：每个后端模块一个文件，封装接口调用与 TS 类型
- `src/store/`：Pinia，`auth`（登录态）与 `permission`（角色/权限码 + 动态路由生成状态）
- `src/router/`：静态路由骨架 + 基于菜单树的动态路由注册
- `src/layout/`：整体布局与自定义侧边栏（`Sidebar.vue`、`menu.ts`）
- `src/views/`：各业务页面（含 `system/release/` 后台发布页）
- `src/styles/`：视觉 token、基础样式与页面公共样式（`pages.css`）
- `src/composables/usePagination.ts`：列表页通用分页封装
