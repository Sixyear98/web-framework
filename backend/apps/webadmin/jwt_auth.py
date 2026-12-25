"""JWT 签发 / 校验。

令牌使用 HS256 对称签名，载荷中携带：
- jti：令牌唯一 ID（用于登出后写入 Redis 黑名单）；
- sub / iss / iat / exp：标准声明（用户名、签发者、签发时间、过期时间）；
- uid / roles / perms：用户 ID、角色编码列表、登录时计算出的权限码列表。

注意：权限码在签发时快照进 token，角色权限变更后需重新登录才生效。
"""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings


@dataclass
class AuthUser:
    """请求上下文中的登录用户信息（由 JWT claims 还原，挂在 request.auth_user 上）。"""

    user_id: int
    username: str
    role_codes: list
    permissions: list

    def has_permission(self, permission: str) -> bool:
        """判断用户是否拥有指定权限码（直接匹配 JWT 快照中的 perms）。"""
        return permission in self.permissions

    def has_role(self, role_code: str) -> bool:
        """判断用户是否拥有指定角色编码。"""
        return role_code in self.role_codes


def create_token(user_id: int, username: str, role_codes, permissions) -> str:
    """签发访问令牌。

    过期时间取自 settings.JWT_ACCESS_TOKEN_EXPIRE_MS（毫秒）。
    jti 每次登录随机生成，登出时按 jti 将令牌加入黑名单直至自然过期。
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(milliseconds=settings.JWT_ACCESS_TOKEN_EXPIRE_MS)
    payload = {
        "jti": str(uuid.uuid4()),
        "sub": username,
        "iss": settings.JWT_ISSUER,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "uid": int(user_id),
        "roles": list(role_codes),
        "perms": list(permissions),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_token(token: str):
    """校验并解码令牌；签名错误、过期、签发者不符等情况统一返回 None。"""
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=["HS256"],
            issuer=settings.JWT_ISSUER,
            options={"require": ["exp", "sub", "iss"]},
        )
    except jwt.PyJWTError:
        return None


def user_from_claims(claims) -> AuthUser:
    """把 JWT claims 还原为 AuthUser 对象，缺失字段使用安全默认值。"""
    return AuthUser(
        user_id=int(claims.get("uid", 0)),
        username=claims.get("sub", ""),
        role_codes=list(claims.get("roles") or []),
        permissions=list(claims.get("perms") or []),
    )


def remaining_seconds(claims) -> int:
    """计算令牌距离过期还剩多少秒（已过期返回 0），用于登出黑名单的 Redis TTL。"""
    exp = claims.get("exp")
    if not exp:
        return 0
    now = int(datetime.now(timezone.utc).timestamp())
    return max(int(exp) - now, 0)
