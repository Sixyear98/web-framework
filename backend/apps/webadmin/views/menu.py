"""菜单管理接口：/system/menu/**。"""

from django.db import connection

from .. import responses, services
from ..constants import ResultCode
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..models import SysMenu
from ..pagination import json_body
from ..serializers import menu_to_dict


def _build_tree(menus, parent_id=0):
    children = []
    for menu in menus:
        if menu.parent_id == parent_id:
            children.append(menu_to_dict(menu, children=_build_tree(menus, menu.id)))
    return children


@endpoint(("GET",), permission="system:menu:list")
def tree_view(request):
    menus = list(SysMenu.objects.all().order_by("sort", "id"))
    return responses.success(_build_tree(menus, 0))


@endpoint(("GET",))
def routes_view(request):
    role_codes = list(request.auth_user.role_codes or [])
    if not role_codes:
        return responses.success([])
    placeholders = ",".join(["%s"] * len(role_codes))
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT DISTINCT m.id, m.parent_id, m.menu_name, m.menu_type, m.path, m.component,
                   m.icon, m.perms, m.sort, m.visible, m.status, m.create_time, m.update_time
            FROM sys_menu m
            INNER JOIN sys_role_menu rm ON rm.menu_id = m.id
            INNER JOIN sys_role r ON r.id = rm.role_id
            WHERE r.role_code IN ({placeholders}) AND m.status = 1
            ORDER BY m.sort ASC, m.id ASC
            """,
            role_codes,
        )
        rows = cursor.fetchall()
    menus = []
    for row in rows:
        menu = SysMenu(
            id=row[0],
            parent_id=row[1],
            menu_name=row[2],
            menu_type=row[3],
            path=row[4],
            component=row[5],
            icon=row[6],
            perms=row[7],
            sort=row[8],
            visible=row[9],
            status=row[10],
            create_time=row[11],
            update_time=row[12],
        )
        if menu.menu_type != 3:
            menus.append(menu)
    return responses.success(_build_tree(menus, 0))


@endpoint(("POST",), permission="system:menu:add", log=("菜单管理", "INSERT"))
def create_view(request):
    body = json_body(request)
    if not body.get("menuName") or body.get("menuType") is None:
        raise BusinessException("请求参数不合法")
    SysMenu.objects.create(
        parent_id=int(body.get("parentId") or 0),
        menu_name=body["menuName"],
        menu_type=int(body["menuType"]),
        path=body.get("path"),
        component=body.get("component"),
        icon=body.get("icon"),
        perms=body.get("perms"),
        sort=0 if body.get("sort") is None else int(body["sort"]),
        visible=1 if body.get("visible") is None else int(body["visible"]),
        status=1 if body.get("status") is None else int(body["status"]),
    )
    return responses.success()


@endpoint(("PUT",), permission="system:menu:edit", log=("菜单管理", "UPDATE"))
def update_view(request):
    body = json_body(request)
    menu_id = body.get("id")
    if menu_id is None:
        raise BusinessException("请求参数不合法")
    services.update_non_null(
        SysMenu,
        int(menu_id),
        body,
        {
            "parentId": "parent_id",
            "menuName": "menu_name",
            "menuType": "menu_type",
            "path": "path",
            "component": "component",
            "icon": "icon",
            "perms": "perms",
            "sort": "sort",
            "visible": "visible",
            "status": "status",
        },
    )
    return responses.success()


@endpoint(("DELETE",), permission="system:menu:remove", log=("菜单管理", "DELETE"))
def delete_view(request, menu_id: int):
    if SysMenu.objects.filter(parent_id=menu_id).exists():
        raise BusinessException("请先删除子菜单/按钮")
    SysMenu.objects.filter(id=menu_id).delete()
    return responses.success()
