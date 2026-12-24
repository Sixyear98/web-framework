"""JWT 签发 / 校验。"""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings


@dataclass
class AuthUser:
    user_id: int
    username: str
    role_codes: list
    permissions: list

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions

    def has_role(self, role_code: str) -> bool:
        return role_code in self.role_codes


def create_token(user_id: int, username: str, role_codes, permissions) -> str:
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
    return AuthUser(
        user_id=int(claims.get("uid", 0)),
        username=claims.get("sub", ""),
        role_codes=list(claims.get("roles") or []),
        permissions=list(claims.get("perms") or []),
    )


def remaining_seconds(claims) -> int:
    exp = claims.get("exp")
    if not exp:
        return 0
    now = int(datetime.now(timezone.utc).timestamp())
    return max(int(exp) - now, 0)
