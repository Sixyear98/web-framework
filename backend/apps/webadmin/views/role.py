"""角色管理接口：/system/role/**。

支持角色类型（预设默认权限）与角色级权限点覆盖（allow 开启 / deny 屏蔽）。
角色最终权限 =（菜单权限 ∪ 显式开启）− 显式屏蔽。
"""

from .. import responses, services
from ..constants import ResultCode
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..models import SysRole
from ..pagination import json_body, offset_of, optional_int, parse_page_params
from ..serializers import page_result, role_to_dict

ROLE_TYPE_VALUES = {
    "SUPER_ADMIN",
    "SYSTEM_ADMIN",
    "BUSINESS_ADMIN",
    "MONITOR",
    "AUDITOR",
    "CUSTOM",
}


@endpoint(("GET",), permission="system:role:list")
def type_list_view(request):
    return responses.success(services.role_presets())


@endpoint(("GET",), permission="system:role:list")
def list_view(request):
    roles = SysRole.objects.filter(deleted=0).order_by("id")
    return responses.success([role_to_dict(role) for role in roles])


@endpoint(("GET",), permission="system:role:list")
def page_view(request):
    page_num, page_size = parse_page_params(request)
    role_name = (request.GET.get("roleName") or "").strip()
    role_type = (request.GET.get("roleType") or "").strip()
    status = optional_int(request, "status")

    queryset = SysRole.objects.filter(deleted=0)
    if role_name:
        queryset = queryset.filter(role_name__contains=role_name)
    if role_type:
        queryset = queryset.filter(role_type=role_type)
    if status is not None:
        queryset = queryset.filter(status=status)
    total = queryset.count()
    offset = offset_of(page_num, page_size)
    roles = list(queryset.order_by("-id")[offset : offset + page_size])
    records = []
    for role in roles:
        item = role_to_dict(role)
        item["effectivePermissions"] = services.role_effective_permissions(role.id)
        records.append(item)
    return responses.success(page_result(records, total, page_num, page_size))


@endpoint(("GET",), permission="system:role:list")
def detail_view(request, role_id: int):
    role = SysRole.objects.filter(id=role_id, deleted=0).first()
    if role is None:
        raise BusinessException("角色不存在", code=ResultCode.NOT_FOUND[0])
    menu_ids = services.role_menu_ids(role.id)
    allow_permissions, deny_permissions = services.role_permission_overrides(role.id)
    effective = services.role_effective_permissions(role.id)
    return responses.success(
        role_to_dict(
            role,
            menu_ids=menu_ids,
            allow_permissions=allow_permissions,
            deny_permissions=deny_permissions,
            effective_permissions=effective,
        )
    )


def _validate_role_type(value):
    role_type = str(value or "CUSTOM").strip()
    if role_type not in ROLE_TYPE_VALUES:
        raise BusinessException("角色类型不合法")
    return role_type


@endpoint(("POST",), permission="system:role:add", log=("角色管理", "INSERT"))
def create_view(request):
    body = json_body(request)
    if not body.get("roleCode") or not body.get("roleName"):
        raise BusinessException("请求参数不合法")
    role_type = _validate_role_type(body.get("roleType"))
    role = SysRole.objects.create(
        role_code=body["roleCode"],
        role_type=role_type,
        role_name=body["roleName"],
        status=1 if body.get("status") is None else int(body["status"]),
        remark=body.get("remark"),
        deleted=0,
    )
    services.replace_role_menus(role.id, body.get("menuIds") or [])
    services.replace_role_permissions(
        role.id,
        body.get("allowPermissions") or [],
        body.get("denyPermissions") or [],
    )
    return responses.success()


@endpoint(("PUT",), permission="system:role:edit", log=("角色管理", "UPDATE"))
def update_view(request):
    body = json_body(request)
    role_id = body.get("id")
    if role_id is None:
        raise BusinessException("请求参数不合法")
    role_id = int(role_id)
    if "roleType" in body and body.get("roleType") is not None:
        body["roleType"] = _validate_role_type(body.get("roleType"))
    services.update_non_null(
        SysRole,
        role_id,
        body,
        {
            "roleCode": "role_code",
            "roleType": "role_type",
            "roleName": "role_name",
            "status": "status",
            "remark": "remark",
        },
    )
    if "menuIds" in body and body.get("menuIds") is not None:
        services.replace_role_menus(role_id, body.get("menuIds") or [])
    if "allowPermissions" in body or "denyPermissions" in body:
        current_allow, current_deny = services.role_permission_overrides(role_id)
        next_allow = (
            body.get("allowPermissions")
            if "allowPermissions" in body and body.get("allowPermissions") is not None
            else current_allow
        )
        next_deny = (
            body.get("denyPermissions")
            if "denyPermissions" in body and body.get("denyPermissions") is not None
            else current_deny
        )
        services.replace_role_permissions(role_id, next_allow, next_deny)
    return responses.success()


@endpoint(("DELETE",), permission="system:role:remove", log=("角色管理", "DELETE"))
def delete_view(request, role_id: int):
    role = SysRole.objects.filter(id=role_id, deleted=0).first()
    if role is None:
        raise BusinessException("角色不存在", code=ResultCode.NOT_FOUND[0])
    if role.role_code == "ADMIN":
        raise BusinessException("内置角色不可删除")
    SysRole.objects.filter(id=role_id, deleted=0).update(deleted=1)
    services.delete_role_permissions(role_id)
    return responses.success()
