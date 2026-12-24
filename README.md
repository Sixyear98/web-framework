# web-framework

纯 Python Web 后台管理项目：**Django 5.2 后端 + Vue3 前端**，使用 MySQL 与 Redis。

## 功能

- 登录认证：图形验证码、BCrypt 密码、JWT（HS256）、Redis 登出黑名单与在线会话
- RBAC：角色类型默认权限预设（超级管理员 / 系统管理员 / 业务管理员 / 运维监控员 / 只读审计员 / 自定义）、
  菜单树授权、角色级权限点开启（allow）/屏蔽（deny）
- 系统管理：用户、角色、菜单、参数配置、字典（类型/数据）、操作日志
- 业务管理：公告管理（增删改查 + Excel 导入导出）
- 监控：在线用户（强制下线）、服务器运行状态、健康检查
- 后台发布：输入/选择 Git 分支，自动更新分支 → 构建并打包后端 → 构建前端 → 发布产物，全过程日志实时展示
- 前端：自定义侧边栏（滑动指示器、平滑折叠、手风琴子菜单、悬浮二级导航、拖拽调宽、拖拽排序）、
  登录页与各管理页面视觉升级

## 目录结构

```
backend/       Django 后端（manage.py / config / apps/webadmin / requirements.txt）
frontend/      Vue3 + Vite 前端
i18n/          前后端共享文案（zh-CN.yaml / en-US.yaml）
sql/           schema.sql 与升级脚本
```

## 快速启动

```powershell
# 1. 后端（Python 固定使用 C:\Python314，依赖已安装；首次可执行 pip install -r requirements.txt）
cd E:\web-framework\backend
C:\Python314\python.exe manage.py runserver 8000

# 2. 前端（另开终端）
cd E:\web-framework\frontend
npm install
npm run dev
```

访问 http://127.0.0.1:5173 ，默认账号 `admin / admin123`。

依赖：MySQL（`web_admin`，默认 `root/root`，首次执行 `sql/schema.sql`）、Redis（密码默认 `redistest`）。
环境变量与配置说明详见 [backend/README.md](backend/README.md) 与 [frontend/README.md](frontend/README.md)。
