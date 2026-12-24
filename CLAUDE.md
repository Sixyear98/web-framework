# CLAUDE.md

本文件为 Claude Code（claude.ai/code）在本仓库中工作时提供指导。

## 项目概述

`web-framework` 是纯 Python 的 Web 后台管理项目：

- **后端**：`backend/`，Django 5.2 + MySQL + Redis，提供 JWT + RBAC 权限、系统管理、公告管理、监控、后台发布等 REST 接口。
- **前端**：`frontend/`，Vue 3 + TypeScript + Element Plus + Vite。
- **共享资源**：`i18n/`（前后端共享 YAML 文案）、`sql/`（数据库结构与升级脚本）。

## 构建/运行命令

> 后端统一使用本机 `C:\Python314\python.exe`，不创建虚拟环境；依赖见 `backend/requirements.txt`。

```powershell
# Django 后端（默认 8000，复用 MySQL web_admin 与 Redis）
cd backend ; C:\Python314\python.exe -m pip install -r requirements.txt ; C:\Python314\python.exe manage.py runserver 8000

# 后端检查
cd backend ; C:\Python314\python.exe manage.py check

# 前端（Vue3 + Vite，代理到 127.0.0.1:8000）
cd frontend ; npm install ; npm run dev ; npm run build
```

## 目录结构

```
backend/                  Django 后端（manage.py / config / apps/webadmin）
├── config/settings.py    数据库、Redis、JWT、后台发布等配置（均可用环境变量覆盖）
└── apps/webadmin/         models / 中间件 / 装饰器 / 序列化 / 视图 / 发布流水线
frontend/                 Vue3 前端（src/api、src/store、src/router、src/layout、src/views、src/styles）
i18n/                     共享中英文文案（frontend 通过 ../../../i18n 读取）
sql/                      schema.sql 与历史升级脚本
```

## 约定

- **数据库**：Django models 均 `managed = False`，映射既有 MySQL `web_admin` 表，不执行自动迁移；
  表结构与种子数据真源是 `sql/schema.sql`，已有库结构升级使用 `sql/` 下的 SQL 脚本并同步更新 `schema.sql`。
- **后端配置**：`backend/config/settings.py` 读取环境变量（`WEB_DB_*`、`WEB_REDIS_URL`、`WEB_JWT_*`、
  `WEB_RELEASE_*` 等），说明见 `backend/README.md`。
- **接口约定**：统一响应 `{code, msg, data}`，业务失败 HTTP 200 + 非 0 `code`；未登录 HTTP 401，无权限 HTTP 403。
  权限码从 JWT claims 读取，角色权限变更后需重新登录生效。
- **角色权限**：角色类型默认权限由 `/system/role/types` 按菜单表动态计算；`sys_role_permission` 存角色级
  `allow`/`deny` 覆盖；最终权限 =（菜单权限 ∪ 显式开启）− 显式屏蔽，用户权限为各启用角色并集。
- **后台发布**：`/system/release/**` 驱动后台线程流水线（更新分支 → 后端 check/打包 zip → 前端 build →
  复制产物 / 执行部署命令），日志增量返回并落盘 `backend/logs/release/`；菜单为一级页签。
- **前端接口层**：`frontend/src/api/request.ts` 负责 `{code,msg,data}` 解包与 401/403 跳转；新增接口按模块放入
  `frontend/src/api/`。Vite proxy 位于 `frontend/vite.config.ts`（转发到 8000）。
- **前端路由与权限**：动态路由来自 `/system/menu/routes`，由 `src/router/dynamic.ts` 按菜单 `component` 映射
  `src/views/**/*.vue`；按钮显隐使用 `v-permission` 指令。
- **侧边栏**：自定义 `frontend/src/layout/Sidebar.vue`，包含指示器滑动、折叠、手风琴、悬浮二级菜单、
  拖拽宽度与拖拽排序；设置面板在左下角，偏好保存在 localStorage。
- **样式**：`src/styles/tokens.css` 定义机架配色变量，`src/styles/pages.css` 为各管理页公共视觉样式。
- **Python 环境**：本机使用 `C:\Python314\python.exe`；不要创建或依赖 `.venv` 运行项目。
- 其他前后端启动、环境变量与模块说明见 `backend/README.md`、`frontend/README.md`、根目录 `README.md`。
