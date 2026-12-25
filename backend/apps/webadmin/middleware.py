"""CORS 与 JWT 认证中间件。

请求处理顺序（settings.MIDDLEWARE）：
1. CorsMiddleware：处理跨域与 OPTIONS 预检；
2. JwtAuthMiddleware：解析 Bearer 令牌，注入 request.auth_user / auth_claims / auth_token，
   并对非公开路径的未认证请求直接返回 HTTP 401。
"""

import json
import logging

from django.conf import settings
from django.http import JsonResponse

from . import jwt_auth, redis_client
from .constants import REDIS_TOKEN_BLACKLIST_PREFIX

logger = logging.getLogger(__name__)

# 允许匿名访问的路径前缀（登录、验证码、健康检查）
PUBLIC_PREFIXES = (
    "/auth/",
    "/actuator/health",
)


def _is_public(path: str) -> bool:
    """判断路径是否属于公开接口（无需 JWT）。"""
    return path == "/auth" or any(path.startswith(prefix) for prefix in PUBLIC_PREFIXES)


class CorsMiddleware:
    """开发环境跨域支持：允许任意来源携带 Authorization / 自定义头访问。"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # OPTIONS 预检请求直接返回空成功体，不走视图
        if request.method == "OPTIONS":
            response = JsonResponse({"code": 0, "msg": "success", "data": None})
        else:
            response = self.get_response(request)
        # 回显请求 Origin 以支持携带凭证的跨域请求；Vary: Origin 防止缓存串源
        origin = request.headers.get("Origin")
        response["Access-Control-Allow-Origin"] = origin or "*"
        response["Vary"] = "Origin"
        response["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response["Access-Control-Allow-Headers"] = (
            "Authorization, Content-Type, Accept-Language, X-Requested-With"
        )
        response["Access-Control-Allow-Credentials"] = "true"
        return response


class JwtAuthMiddleware:
    """解析 Authorization: Bearer <token>，写入 request.auth_user / auth_claims / auth_token；
    受保护路径未认证时直接返回 HTTP 401。

    令牌失效条件：签名/过期校验失败，或 jti 命中 Redis 黑名单（已登出）。
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 每次请求先重置认证上下文，避免复用残留
        request.auth_user = None
        request.auth_claims = None
        request.auth_token = None

        token = self._resolve_token(request)
        if token:
            claims = jwt_auth.decode_token(token)
            if claims:
                # 登出时会把 jti 写入黑名单直至令牌自然过期
                jti = claims.get("jti")
                blacklisted = bool(jti) and redis_client.exists(
                    REDIS_TOKEN_BLACKLIST_PREFIX + str(jti)
                )
                if not blacklisted:
                    request.auth_user = jwt_auth.user_from_claims(claims)
                    request.auth_claims = claims
                    request.auth_token = token

        # 非公开路径且未通过认证：直接返回 HTTP 401，前端拦截器据此跳转登录页
        if request.auth_user is None and not _is_public(request.path_info):
            return JsonResponse(
                {"code": 401, "msg": "未登录或登录已过期", "data": None},
                status=401,
            )
        return self.get_response(request)

    @staticmethod
    def _resolve_token(request):
        """从配置的请求头中提取 Bearer 令牌，格式不符返回 None。"""
        header = request.headers.get(settings.JWT_HEADER)
        prefix = settings.JWT_TOKEN_PREFIX + " "
        if header and header.startswith(prefix):
            return header[len(prefix) :]
        return None
