"""关联表（复合主键，无自增 id）、角色权限点覆盖与通用更新辅助。

本模块集中处理三类跨视图复用的数据访问逻辑：
1. 用户-角色、角色-菜单关联表的读写（表为复合主键，ORM 不便映射，因此走原生 SQL）；
2. 角色权限点覆盖（sys_role_permission 的 allow/deny）与最终生效权限计算：
   角色最终权限 =（菜单权限 ∪ 显式开启）− 显式屏蔽，
   用户权限 = 其全部启用角色最终权限的并集；
3. 角色类型的默认菜单/默认权限预设，以及按「非 null 才更新」语义的通用更新函数。
"""

from django.db import connection

from .models import SysMenu


def user_role_ids(user_id: int):
    """查询用户当前绑定的全部角色 ID（不区分角色是否启用/删除，用于回显编辑表单）。"""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT role_id FROM sys_user_role WHERE user_id = %s", [user_id]
        )
        return [row[0] for row in cursor.fetchall()]


def replace_user_roles(user_id: int, role_ids):
    """全量替换用户的角色绑定：先删后插，空列表表示清空该用户全部角色。"""
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sys_user_role WHERE user_id = %s", [user_id])
        if role_ids:
            cursor.executemany(
                "INSERT INTO sys_user_role (user_id, role_id) VALUES (%s, %s)",
                [(user_id, int(role_id)) for role_id in role_ids],
            )


def role_menu_ids(role_id: int):
    """查询角色已勾选的菜单 ID 列表（用于角色编辑表单回显）。"""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT menu_id FROM sys_role_menu WHERE role_id = %s", [role_id]
        )
        return [row[0] for row in cursor.fetchall()]


def replace_role_menus(role_id: int, menu_ids):
    """全量替换角色的菜单授权：先删后插。"""
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sys_role_menu WHERE role_id = %s", [role_id])
        if menu_ids:
            cursor.executemany(
                "INSERT INTO sys_role_menu (role_id, menu_id) VALUES (%s, %s)",
                [(role_id, int(menu_id)) for menu_id in menu_ids],
            )


def normalized_permission_overrides(allow_permissions, deny_permissions):
    """规范化权限覆盖：去重、去空，且同一权限同时开启与屏蔽时以屏蔽为准。

    返回 (allow 列表, deny 列表)，两者均按字典序排序，便于稳定写入与比较。
    """
    deny = sorted(
        {str(code).strip() for code in (deny_permissions or []) if str(code).strip()}
    )
    deny_set = set(deny)
    # allow 中剔除已被 deny 的权限码，避免同一权限出现两条覆盖记录产生歧义
    allow = sorted(
        {
            str(code).strip()
            for code in (allow_permissions or [])
            if str(code).strip() and str(code).strip() not in deny_set
        }
    )
    return allow, deny


def role_permission_overrides(role_id: int):
    """读取角色在 sys_role_permission 中的显式 allow/deny 覆盖并规范化。"""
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
    """全量替换角色的权限覆盖记录（先规范化，再先删后插）。"""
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
    """删除角色的全部权限覆盖记录（例如角色被删除或改为不落覆盖时清理）。"""
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM sys_role_permission WHERE role_id = %s", [role_id])


def role_base_permissions(role_id: int):
    """角色菜单权限：由 sys_role_menu 关联的启用菜单上的 perms 汇集而来。

    注意只统计 status=1（启用）的菜单，停用菜单的 perms 不授予角色。
    """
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
    """用户当前「有效」的角色 ID：仅包含未删除且启用的角色。"""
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
    """用户权限 = 其全部启用角色最终生效权限的并集（JWT 中的 perms 即由此生成）。"""
    perms = set()
    for role_id in user_active_role_ids(user_id):
        perms.update(role_effective_permissions(role_id))
    return sorted(perms)


def role_presets():
    """按当前菜单表动态计算各角色类型的默认菜单与默认权限。

    规则：
    - 先取全量菜单按 sort、id 排序，构建 id -> 菜单 的映射；
    - SUPER_ADMIN 拥有全部菜单及其权限；
    - SYSTEM_ADMIN / BUSINESS_ADMIN / MONITOR 按菜单 path 前缀或 perms 前缀匹配对应模块；
    - AUDITOR 只取目录与菜单（menu_type 1/2）节点，不含按钮权限；
    - 匹配到任一菜单时会递归补齐所有祖先节点，保证前端能构建完整菜单树；
    - CUSTOM 不套用默认值，由管理员手动配置。
    """
    menus = list(SysMenu.objects.all().order_by("sort", "id"))
    by_id = {menu.id: menu for menu in menus}
    all_ids = [menu.id for menu in menus]

    def ids_with_ancestors(predicate):
        """选出满足 predicate 的菜单，并向上补齐其所有祖先菜单 ID（去重、排序）。"""
        ids = {menu.id for menu in menus if predicate(menu)}
        for menu_id in list(ids):
            parent_id = by_id[menu_id].parent_id
            while parent_id and parent_id in by_id and parent_id not in ids:
                ids.add(parent_id)
                parent_id = by_id[parent_id].parent_id
        return sorted(ids)

    def module_ids(prefix):
        """按模块前缀匹配菜单：路由 path 以 /<prefix> 开头，或权限码以 <prefix>: 开头。"""
        return ids_with_ancestors(
            lambda menu: (
                (menu.path or "").startswith("/" + prefix)
                or (menu.perms or "").startswith(prefix + ":")
            )
        )

    def perms_of(menu_ids):
        """收集给定菜单 ID 集合中所有非空 perms，去重排序。"""
        id_set = set(menu_ids)
        return sorted(
            {menu.perms for menu in menus if menu.id in id_set and menu.perms}
        )

    # 各模块对应的菜单 ID 集合
    system_ids = module_ids("system")
    business_ids = module_ids("business")
    monitor_ids = module_ids("monitor")
    # 只读角色只包含目录(1)与菜单(2)节点，排除按钮(3)对应的操作权限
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

    用于 PATCH 风格的局部更新：未出现在 payload 或值为 null 的字段保持数据库原值不变。

    :param model: 目标 ORM 模型类
    :param instance_id: 主键值
    :param payload: 前端提交的 JSON 字典（键为 camelCase 字段名）
    :param mapping: {JSON 字段名: ORM 列字段名}
    :return: 实际被更新的 {ORM 列字段名: 新值} 字典
    """
    changes = {}
    for json_key, column in mapping.items():
        if json_key in payload and payload[json_key] is not None:
            changes[column] = payload[json_key]
    if changes:
        model.objects.filter(pk=instance_id).update(**changes)
    return changes
