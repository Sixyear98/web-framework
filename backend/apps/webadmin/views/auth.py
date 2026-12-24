"""认证接口：/auth/captcha、/auth/login、/auth/logout。"""

import bcrypt
from django.conf import settings
from django.db import connection

from .. import captcha, jwt_auth, redis_client, responses, services
from ..constants import (
    REDIS_ONLINE_USER_PREFIX,
    REDIS_TOKEN_BLACKLIST_PREFIX,
    ResultCode,
)
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..models import SysUser
from ..pagination import json_body

REQUIRED_FIELD_MESSAGES = {
    "username": "登录账号不能为空",
    "password": "密码不能为空",
    "captchaCode": "验证码不能为空",
    "captchaId": "验证码 ID 不能为空",
}


def _resolve_token(request):
    header = request.headers.get(settings.JWT_HEADER)
    prefix = settings.JWT_TOKEN_PREFIX + " "
    if header and header.startswith(prefix):
        return header[len(prefix) :]
    return None


@endpoint(("GET",), public=True)
def captcha_view(request):
    return responses.success(captcha.generate())


@endpoint(("POST",), public=True)
def login_view(request):
    body = json_body(request)
    for field, message in REQUIRED_FIELD_MESSAGES.items():
        if not body.get(field) or str(body.get(field)).strip() == "":
            raise BusinessException(message)

    if not captcha.verify(str(body["captchaId"]), str(body["captchaCode"])):
        raise BusinessException("验证码错误或已过期", code=ResultCode.BAD_REQUEST[0])

    user = SysUser.objects.filter(username=body["username"], deleted=0).first()
    if user is None or not _check_password(str(body["password"]), user.password):
        raise BusinessException.of_key(ResultCode.UNAUTHORIZED, "账号或密码错误")
    if user.status == 0:
        raise BusinessException.of_key(ResultCode.UNAUTHORIZED, "账号已停用")

    role_codes = _role_codes(user.id)
    permissions = _permissions(user.id)
    token = jwt_auth.create_token(user.id, user.username, role_codes, permissions)
    redis_client.set_with_expire(
        REDIS_ONLINE_USER_PREFIX + str(user.id),
        user.username,
        settings.JWT_ACCESS_TOKEN_EXPIRE_MS // 1000,
    )
    return responses.success(
        {
            "token": token,
            "userId": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "roleCodes": role_codes,
            "permissions": permissions,
        }
    )


@endpoint(("POST",), public=True)
def logout_view(request):
    token = _resolve_token(request)
    if token:
        claims = jwt_auth.decode_token(token)
        if claims:
            remaining = jwt_auth.remaining_seconds(claims)
            jti = claims.get("jti")
            if remaining > 0 and jti:
                redis_client.set_with_expire(
                    REDIS_TOKEN_BLACKLIST_PREFIX + str(jti), "1", remaining
                )
            uid = claims.get("uid")
            if uid is not None:
                redis_client.delete(REDIS_ONLINE_USER_PREFIX + str(uid))
    return responses.success()


def _check_password(raw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(raw.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _role_codes(user_id: int):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT DISTINCT r.role_code
            FROM sys_role r
            INNER JOIN sys_user_role ur ON ur.role_id = r.id
            WHERE ur.user_id = %s AND r.deleted = 0 AND r.status = 1
            """,
            [user_id],
        )
        return sorted(row[0] for row in cursor.fetchall())


def _permissions(user_id: int):
    return services.user_effective_permissions(user_id)
