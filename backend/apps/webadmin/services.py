"""关联表（复合主键，无自增 id）、角色权限点覆盖与通用更新辅助。"""

from django.db import connection

from .models import SysMenu


def user_role_ids(user_id: int):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT role_id FROM sys_user_role WHERE user_id = %s", [user_id]
        )
        return [row[0] for row in cursor.fetchall()]


def replace_user_roles(user_id: int, role_ids):
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sys_user_role WHERE user_id = %s", [user_id])
        if role_ids:
            cursor.executemany(
                "INSERT INTO sys_user_role (user_id, role_id) VALUES (%s, %s)",
                [(user_id, int(role_id)) for role_id in role_ids],
            )


def role_menu_ids(role_id: int):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT menu_id FROM sys_role_menu WHERE role_id = %s", [role_id]
        )
        return [row[0] for row in cursor.fetchall()]


def replace_role_menus(role_id: int, menu_ids):
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sys_role_menu WHERE role_id = %s", [role_id])
        if menu_ids:
            cursor.executemany(
                "INSERT INTO sys_role_menu (role_id, menu_id) VALUES (%s, %s)",
                [(role_id, int(menu_id)) for menu_id in menu_ids],
            )


def normalized_permission_overrides(allow_permissions, deny_permissions):
    """规范化权限覆盖：去重、去空，且同一权限同时开启与屏蔽时以屏蔽为准。"""
    deny = sorted(
        {str(code).strip() for code in (deny_permissions or []) if str(code).strip()}
    )
    deny_set = set(deny)
    allow = sorted(
        {
            str(code).strip()
            for code in (allow_permissions or [])
            if str(code).strip() and str(code).strip() not in deny_set
        }
    )
    return allow, deny


def role_permission_overrides(role_id: int):
    allow, deny = [], []
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT perm_code, effect FROM sys_role_permission WHERE role_id = %s",
            [role_id],
        )
        for perm_code, effect in cursor.fetchall():
            if effect == "allow":
                allow.append(perm_code)
            elif effect == "deny":
                deny.append(perm_code)
    return normalized_permission_overrides(allow, deny)


def replace_role_permissions(role_id: int, allow_permissions, deny_permissions):
    allow, deny = normalized_permission_overrides(allow_permissions, deny_permissions)
    rows = [(role_id, code, "allow") for code in allow] + [
        (role_id, code, "deny") for code in deny
    ]
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sys_role_permission WHERE role_id = %s", [role_id])
        if rows:
            cursor.executemany(
                "INSERT INTO sys_role_permission (role_id, perm_code, effect) VALUES (%s, %s, %s)",
                rows,
            )


def delete_role_permissions(role_id: int):
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sys_role_permission WHERE role_id = %s", [role_id])


def role_base_permissions(role_id: int):
    """角色菜单权限：由 sys_role_menu 关联的启用菜单上的 perms 汇集而来。"""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT DISTINCT m.perms
            FROM sys_menu m
            INNER JOIN sys_role_menu rm ON rm.menu_id = m.id
            WHERE rm.role_id = %s AND m.perms IS NOT NULL AND m.status = 1
            """,
            [role_id],
        )
        return [row[0] for row in cursor.fetchall() if row[0]]


def role_effective_permissions(role_id: int):
    """角色最终生效权限 =（菜单权限 ∪ 显式开启）− 显式屏蔽。"""
    base = set(role_base_permissions(role_id))
    allow, deny = role_permission_overrides(role_id)
    return sorted((base | set(allow)) - set(deny))


def user_active_role_ids(user_id: int):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT r.id
            FROM sys_role r
            INNER JOIN sys_user_role ur ON ur.role_id = r.id
            WHERE ur.user_id = %s AND r.deleted = 0 AND r.status = 1
            """,
            [user_id],
        )
        return [row[0] for row in cursor.fetchall()]


def user_effective_permissions(user_id: int):
    """用户权限 = 其全部启用角色最终生效权限的并集。"""
    perms = set()
    for role_id in user_active_role_ids(user_id):
        perms.update(role_effective_permissions(role_id))
    return sorted(perms)


def role_presets():
    """按当前菜单表动态计算各角色类型的默认菜单与默认权限。"""
    menus = list(SysMenu.objects.all().order_by("sort", "id"))
    by_id = {menu.id: menu for menu in menus}
    all_ids = [menu.id for menu in menus]

    def ids_with_ancestors(predicate):
        ids = {menu.id for menu in menus if predicate(menu)}
        for menu_id in list(ids):
            parent_id = by_id[menu_id].parent_id
            while parent_id and parent_id in by_id and parent_id not in ids:
                ids.add(parent_id)
                parent_id = by_id[parent_id].parent_id
        return sorted(ids)

    def module_ids(prefix):
        return ids_with_ancestors(
            lambda menu: (
                (menu.path or "").startswith("/" + prefix)
                or (menu.perms or "").startswith(prefix + ":")
            )
        )

    def perms_of(menu_ids):
        id_set = set(menu_ids)
        return sorted(
            {menu.perms for menu in menus if menu.id in id_set and menu.perms}
        )

    system_ids = module_ids("system")
    business_ids = module_ids("business")
    monitor_ids = module_ids("monitor")
    read_ids = ids_with_ancestors(lambda menu: menu.menu_type in (1, 2))

    return [
        {
            "value": "SUPER_ADMIN",
            "label": "超级管理员",
            "description": "拥有全部菜单与操作权限，适用于系统最高管理者",
            "defaultMenuIds": all_ids,
            "defaultPermissions": perms_of(all_ids),
        },
        {
            "value": "SYSTEM_ADMIN",
            "label": "系统管理员",
            "description": "管理用户、角色、菜单、参数、字典与操作日志",
            "defaultMenuIds": system_ids,
            "defaultPermissions": perms_of(system_ids),
        },
        {
            "value": "BUSINESS_ADMIN",
            "label": "业务管理员",
            "description": "管理业务公告的增删改查与 Excel 导入导出",
            "defaultMenuIds": business_ids,
            "defaultPermissions": perms_of(business_ids),
        },
        {
            "value": "MONITOR",
            "label": "运维监控员",
            "description": "查看在线用户与服务器状态，可执行强制下线",
            "defaultMenuIds": monitor_ids,
            "defaultPermissions": perms_of(monitor_ids),
        },
        {
            "value": "AUDITOR",
            "label": "只读审计员",
            "description": "仅拥有各模块菜单查看权限，不可执行新增、修改、删除",
            "defaultMenuIds": read_ids,
            "defaultPermissions": perms_of(read_ids),
        },
        {
            "value": "CUSTOM",
            "label": "自定义角色",
            "description": "不套用默认权限，菜单与权限点完全手动配置",
            "defaultMenuIds": [],
            "defaultPermissions": [],
        },
    ]


def update_non_null(model, instance_id: int, payload: dict, mapping: dict):
    """按原 MyBatis `<if test="x != null">` 语义，只更新 payload 中存在且非 null 的字段。

    :param mapping: {JSON 字段名: ORM 列字段名}
    """
    changes = {}
    for json_key, column in mapping.items():
        if json_key in payload and payload[json_key] is not None:
            changes[column] = payload[json_key]
    if changes:
        model.objects.filter(pk=instance_id).update(**changes)
    return changes
