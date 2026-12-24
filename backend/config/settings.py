"""Django settings for web-framework backend."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "django-insecure-web-framework-dev-secret-key"
)
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "apps.webadmin",
]

MIDDLEWARE = [
    "apps.webadmin.middleware.CorsMiddleware",
    "apps.webadmin.middleware.JwtAuthMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = []

WSGI_APPLICATION = "config.wsgi.application"

# ---------------------------------------------------------------------------
# 数据库：MySQL 库 web_admin 与既有表结构（models managed=False）
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("WEB_DB_NAME", "web_admin"),
        "USER": os.environ.get("WEB_DB_USER", "root"),
        "PASSWORD": os.environ.get("WEB_DB_PASSWORD", "root"),
        "HOST": os.environ.get("WEB_DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("WEB_DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
        },
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = False
USE_TZ = False

# ---------------------------------------------------------------------------
# 认证 / 缓存：Redis key 空间与 JWT 参数
# ---------------------------------------------------------------------------
JWT_SECRET = os.environ.get(
    "WEB_JWT_SECRET", "change-this-secret-change-this-secret-32b"
)
JWT_ISSUER = os.environ.get("WEB_JWT_ISSUER", "web-framework")
JWT_ACCESS_TOKEN_EXPIRE_MS = int(
    os.environ.get("WEB_JWT_EXPIRE_MS", str(2 * 60 * 60 * 1000))
)
JWT_HEADER = os.environ.get("WEB_JWT_HEADER", "Authorization")
JWT_TOKEN_PREFIX = os.environ.get("WEB_JWT_TOKEN_PREFIX", "Bearer")

REDIS_URL = os.environ.get("WEB_REDIS_URL", "redis://:redistest@127.0.0.1:6379/0")

# ---------------------------------------------------------------------------
# 后台发布配置：Git 仓库目录 / 远端名 / 前端工程目录 / 产物发布目录 / 额外发布命令
# ---------------------------------------------------------------------------
RELEASE_REPO_DIR = os.environ.get("WEB_RELEASE_REPO_DIR", str(BASE_DIR.parent))
RELEASE_REMOTE = os.environ.get("WEB_RELEASE_REMOTE", "origin")
# 后端工程目录（Django manage.py 所在目录）与后端打包产物输出目录
RELEASE_BACKEND_DIR = os.environ.get("WEB_RELEASE_BACKEND_DIR", str(BASE_DIR))
RELEASE_BACKEND_DIST_DIR = os.environ.get(
    "WEB_RELEASE_BACKEND_DIST_DIR", str(BASE_DIR / "dist")
)
RELEASE_FRONTEND_DIR = os.environ.get(
    "WEB_RELEASE_FRONTEND_DIR",
    str(BASE_DIR.parent / "frontend"),
)
# 配置后会把前端 dist/ 产物复制到该目录（例如 Nginx 静态目录）；留空则仅构建并保留 dist
RELEASE_PUBLISH_DIR = os.environ.get("WEB_RELEASE_PUBLISH_DIR", "")
# 发布完成后的附加命令（在仓库根目录执行，例如重启服务）；留空则不执行
RELEASE_DEPLOY_COMMAND = os.environ.get("WEB_RELEASE_DEPLOY_COMMAND", "")
RELEASE_LOG_DIR = os.environ.get(
    "WEB_RELEASE_LOG_DIR", str(BASE_DIR / "logs" / "release")
)
# 是否允许工作区存在未提交修改时继续发布（默认不允许，避免误覆盖本地改动）
RELEASE_ALLOW_DIRTY = os.environ.get("WEB_RELEASE_ALLOW_DIRTY", "0") == "1"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "%(asctime)s [%(levelname)s] %(name)s - %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}
