# web-framework 后端（Django）

`web-framework` 纯 Python 后台管理项目的 Django 后端，提供 JWT + RBAC 权限、系统管理、公告管理、监控与后台发布等接口，
供仓库根目录的 Vue3 前端（`../frontend`）联调调用。

## 环境要求

- Python 3.10+（本机固定使用 `C:\Python314`，已验证 Python 3.14.6）
- MySQL 5.7+/8.0+，已执行 `../sql/schema.sql`（默认库 `web_admin`，`root/root`）
- Redis（默认 `redis://:redistest@127.0.0.1:6379/0`，存放验证码、token 黑名单、在线会话）

## 启动

依赖直接安装在 `C:\Python314` 环境中，不使用虚拟环境：

```powershell
cd E:\web-framework\backend

# 首次或依赖变更时安装（本机已安装，可跳过）
C:\Python314\python.exe -m pip install -r requirements.txt

# 默认连接 127.0.0.1:3306/web_admin (root/root) 与 127.0.0.1:6379 (密码 redistest)
C:\Python314\python.exe manage.py runserver 8000
```

（`python` / `py` 在本机即指向 `C:\Python314\python.exe`，直接写 `python manage.py runserver 8000` 等价。）

启动后可访问：

| 用途 | 地址 |
|---|---|
| 健康检查（Actuator 兼容格式） | http://127.0.0.1:8000/actuator/health |
| 验证码 | http://127.0.0.1:8000/auth/captcha |

默认账号：`admin` / `admin123`。

## 前端联调

```powershell
cd E:\web-framework\frontend
npm install
npm run dev
```

Vite dev server（`http://127.0.0.1:5173`）已把 `/auth`、`/system`、`/business`、`/monitor`、`/actuator`
代理到 Django 的 `http://127.0.0.1:8000`。也可在 `.env.development` 设置 `VITE_API_BASE_URL` 直连
（后端已内置宽松 CORS）。

## 环境变量（可选覆盖）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WEB_DB_HOST` / `WEB_DB_PORT` | `127.0.0.1` / `3306` | MySQL 地址 |
| `WEB_DB_NAME` | `web_admin` | 数据库名 |
| `WEB_DB_USER` / `WEB_DB_PASSWORD` | `root` / `root` | MySQL 账号 |
| `WEB_REDIS_URL` | `redis://:redistest@127.0.0.1:6379/0` | Redis 连接串 |
| `WEB_JWT_SECRET` | `change-this-secret-change-this-secret-32b` | HS256 密钥（生产必须替换） |
| `WEB_JWT_ISSUER` | `web-framework` | JWT `iss` |
| `WEB_JWT_EXPIRE_MS` | `7200000` | access token 有效期（毫秒） |
| `DJANGO_SECRET_KEY` / `DJANGO_DEBUG` | 开发默认值 / `1` | Django 自身配置 |
| `WEB_RELEASE_REPO_DIR` | 项目根目录（`backend/..`） | 后台发布使用的 Git 仓库目录 |
| `WEB_RELEASE_REMOTE` | `origin` | Git 远端名称 |
| `WEB_RELEASE_BACKEND_DIR` | `backend/` | Django 后端目录（`manage.py` 所在目录） |
| `WEB_RELEASE_BACKEND_DIST_DIR` | `backend/dist` | 后端打包 zip 输出目录 |
| `WEB_RELEASE_FRONTEND_DIR` | `frontend/` | 前端工程目录 |
| `WEB_RELEASE_PUBLISH_DIR` | 空 | 前端 `dist/` 发布目标目录；为空时仅构建保留 `dist/` |
| `WEB_RELEASE_DEPLOY_COMMAND` | 空 | 发布完成后的附加命令（在仓库根目录执行，例如重启服务） |
| `WEB_RELEASE_LOG_DIR` | `backend/logs/release` | 发布日志落盘目录 |
| `WEB_RELEASE_ALLOW_DIRTY` | `0` | 设为 `1` 时允许工作区有未提交修改仍继续发布 |

## 实现要点

- **数据层**：`apps/webadmin/models.py` 使用 `managed = False` 映射既有 `sys_*` 表，不执行建表/迁移；
  关联表 `sys_user_role` / `sys_role_menu` 用原生 SQL 读写。表结构与种子数据以 `../sql/schema.sql` 为准。
- **统一响应**：`{code, msg, data}`，业务失败 HTTP 200 + 非 0 `code`；未登录返回 HTTP 401，无权限返回 HTTP 403。
- **认证**：`/auth/captcha` 生成 4 位 PNG 验证码（Redis 120 秒有效、一次性）；`/auth/login` BCrypt 校验密码，
  签发 HS256 JWT（`jti/sub/iss/iat/exp/uid/roles/perms`）；`/auth/logout` 写 Redis 黑名单并清在线会话。
- **权限**：`@endpoint(methods, permission=..., log=...)` 统一做方法、登录、权限码校验与操作日志落库
  （`sys_oper_log`）。权限码直接从 JWT claims 读取，权限变更后需重新登录生效。
- **角色类型与权限覆盖**：`sys_role.role_type` 记录角色类型（`SUPER_ADMIN / SYSTEM_ADMIN / BUSINESS_ADMIN /
  MONITOR / AUDITOR / CUSTOM`），`/system/role/types` 按当前菜单表动态返回各类型默认菜单与默认权限；
  `sys_role_permission(role_id, perm_code, effect)` 记录角色级显式开启（`allow`）/屏蔽（`deny`）的权限点。
  最终权限计算：`角色生效权限 =（菜单权限 ∪ 显式开启）− 显式屏蔽`，用户权限为全部启用角色生效权限的并集。
  已有库升级请执行 `../sql/2026_role_permissions.sql`（新库直接使用更新后的 `schema.sql`）。
- **模块接口**：`/system/{user,role,menu,config,dict,log}`、`/business/notice`（含 Excel 导入导出）、
  `/monitor/{online,server}`、`/actuator/health` 均已实现。
- **后台发布**：`/system/release/**` 提供分支列表（`git ls-remote --heads`）、启动发布、当前/指定任务增量日志查询。
  发布流水线在后台线程中依次执行：`git fetch` + `git checkout -B <branch> origin/<branch>` → 后端构建
  （`manage.py check` + 字节码编译 + 源码 zip 打包到 `backend/dist/`）→ 前端 `npm run build` → 复制前端 `dist/`
  到 `WEB_RELEASE_PUBLISH_DIR`、复制后端 zip 到 `publish/backend/` → 执行 `WEB_RELEASE_DEPLOY_COMMAND`；
  每行日志同时落盘并支持前端轮询增量展示。默认要求工作区干净（存在未提交修改时中止），避免自动发布覆盖本地改动。
  菜单为一级页签（位于业务管理之后），权限：`system:release:list`、`system:release:execute`。
- **测试/验证**：`python manage.py check` 通过；已用真实 MySQL/Redis 与无头浏览器完成登录、各模块 CRUD、
  导入导出、权限与侧边栏交互验证。

## 目录

```
backend/
├── manage.py
├── requirements.txt
├── config/                 # Django settings / urls / wsgi / asgi（PyMySQL 驱动注册）
└── apps/webadmin/
    ├── models.py           # managed=False ORM 映射
    ├── middleware.py       # CORS + JWT 认证
    ├── decorators.py       # endpoint：权限校验 / 异常翻译 / 操作日志
    ├── jwt_auth.py         # JWT 签发与解析
    ├── captcha.py          # Pillow 图形验证码
    ├── redis_client.py     # Redis 连接
    ├── release_service.py  # 后台发布流水线与任务日志
    └── views/              # auth / user / role / menu / config / dict / log / business / monitor / release
```
