"""CORS 与 JWT 认证中间件。"""

import json
import logging

from django.conf import settings
from django.http import JsonResponse

from . import jwt_auth, redis_client
from .constants import REDIS_TOKEN_BLACKLIST_PREFIX

logger = logging.getLogger(__name__)

PUBLIC_PREFIXES = (
    "/auth/",
    "/actuator/health",
)


def _is_public(path: str) -> bool:
    return path == "/auth" or any(path.startswith(prefix) for prefix in PUBLIC_PREFIXES)


class CorsMiddleware:
    """开发环境跨域支持：允许任意来源携带 Authorization / 自定义头访问。"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "OPTIONS":
            response = JsonResponse({"code": 0, "msg": "success", "data": None})
        else:
            response = self.get_response(request)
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
    受保护路径未认证时直接返回 HTTP 401。"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.auth_user = None
        request.auth_claims = None
        request.auth_token = None

        token = self._resolve_token(request)
        if token:
            claims = jwt_auth.decode_token(token)
            if claims:
                jti = claims.get("jti")
                blacklisted = bool(jti) and redis_client.exists(
                    REDIS_TOKEN_BLACKLIST_PREFIX + str(jti)
                )
                if not blacklisted:
                    request.auth_user = jwt_auth.user_from_claims(claims)
                    request.auth_claims = claims
                    request.auth_token = token

        if request.auth_user is None and not _is_public(request.path_info):
            return JsonResponse(
                {"code": 401, "msg": "未登录或登录已过期", "data": None},
                status=401,
            )
        return self.get_response(request)

    @staticmethod
    def _resolve_token(request):
        header = request.headers.get(settings.JWT_HEADER)
        prefix = settings.JWT_TOKEN_PREFIX + " "
        if header and header.startswith(prefix):
            return header[len(prefix) :]
        return None
