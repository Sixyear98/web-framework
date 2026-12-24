"""用户管理接口：/system/user/**。"""

import bcrypt
from django.db.models import Q

from .. import responses, services
from ..constants import ResultCode
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..models import SysUser
from ..pagination import json_body, offset_of, optional_int, parse_page_params
from ..serializers import page_result, user_to_dict


def _hash_password(raw: str) -> str:
    return bcrypt.hashpw(
        raw.encode("utf-8"), bcrypt.gensalt(rounds=10, prefix=b"2a")
    ).decode("utf-8")


@endpoint(("GET",), permission="system:user:list")
def page_view(request):
    page_num, page_size = parse_page_params(request)
    username = (request.GET.get("username") or "").strip()
    status = optional_int(request, "status")

    queryset = SysUser.objects.filter(deleted=0)
    if username:
        queryset = queryset.filter(username__contains=username)
    if status is not None:
        queryset = queryset.filter(status=status)
    total = queryset.count()
    offset = offset_of(page_num, page_size)
    users = list(queryset.order_by("-id")[offset : offset + page_size])
    records = [user_to_dict(user, role_ids=None) for user in users]
    return responses.success(page_result(records, total, page_num, page_size))


@endpoint(("GET",), permission="system:user:list")
def detail_view(request, user_id: int):
    user = SysUser.objects.filter(id=user_id, deleted=0).first()
    if user is None:
        raise BusinessException("用户不存在", code=ResultCode.NOT_FOUND[0])
    role_ids = services.user_role_ids(user.id)
    return responses.success(user_to_dict(user, role_ids=role_ids))


@endpoint(("POST",), permission="system:user:add", log=("用户管理", "INSERT"))
def create_view(request):
    body = json_body(request)
    username = body.get("username")
    password = body.get("password")
    nickname = body.get("nickname")
    if not username or not password or not nickname:
        raise BusinessException("请求参数不合法")
    if SysUser.objects.filter(username=username, deleted=0).exists():
        raise BusinessException("登录账号已存在")
    user = SysUser.objects.create(
        username=username,
        password=_hash_password(str(password)),
        nickname=nickname,
        email=body.get("email"),
        phone=body.get("phone"),
        avatar=body.get("avatar"),
        status=1 if body.get("status") is None else int(body["status"]),
        remark=body.get("remark"),
        deleted=0,
    )
    services.replace_user_roles(user.id, body.get("roleIds") or [])
    return responses.success()


@endpoint(("PUT",), permission="system:user:edit", log=("用户管理", "UPDATE"))
def update_view(request):
    body = json_body(request)
    user_id = body.get("id")
    if user_id is None:
        raise BusinessException("请求参数不合法")
    user = SysUser.objects.filter(id=user_id, deleted=0).first()
    if user is None:
        raise BusinessException("用户不存在", code=ResultCode.NOT_FOUND[0])

    payload = dict(body)
    password = payload.get("password")
    if password is not None and str(password).strip() != "":
        payload["password"] = _hash_password(str(password))
    else:
        payload.pop("password", None)

    services.update_non_null(
        SysUser,
        user.id,
        payload,
        {
            "nickname": "nickname",
            "email": "email",
            "phone": "phone",
            "avatar": "avatar",
            "status": "status",
            "remark": "remark",
            "password": "password",
        },
    )
    if "roleIds" in body and body.get("roleIds") is not None:
        services.replace_user_roles(user.id, body.get("roleIds") or [])
    return responses.success()


@endpoint(("DELETE",), permission="system:user:remove", log=("用户管理", "DELETE"))
def delete_view(request, user_id: int):
    SysUser.objects.filter(id=user_id, deleted=0).update(deleted=1)
    return responses.success()
