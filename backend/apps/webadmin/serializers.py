"""ORM 对象 -> 前端 JSON（camelCase）。"""

from datetime import date, datetime


def fmt_time(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    return str(value)


def menu_to_dict(menu, children=None):
    if children is None:
        children = []
    return {
        "id": menu.id,
        "parentId": menu.parent_id,
        "menuName": menu.menu_name,
        "menuType": menu.menu_type,
        "path": menu.path,
        "component": menu.component,
        "icon": menu.icon,
        "perms": menu.perms,
        "sort": menu.sort,
        "visible": menu.visible,
        "status": menu.status,
        "createTime": fmt_time(menu.create_time),
        "updateTime": fmt_time(menu.update_time),
        "children": children,
    }


def user_to_dict(user, role_ids=None, include_password=False):
    data = {
        "id": user.id,
        "username": user.username,
        "password": user.password if include_password else None,
        "nickname": user.nickname,
        "email": user.email,
        "phone": user.phone,
        "avatar": user.avatar,
        "status": user.status,
        "remark": user.remark,
        "createTime": fmt_time(user.create_time),
        "updateTime": fmt_time(user.update_time),
        "roleIds": role_ids,
    }
    return data


def role_to_dict(
    role,
    menu_ids=None,
    allow_permissions=None,
    deny_permissions=None,
    effective_permissions=None,
):
    return {
        "id": role.id,
        "roleCode": role.role_code,
        "roleType": role.role_type or "CUSTOM",
        "roleName": role.role_name,
        "status": role.status,
        "remark": role.remark,
        "createTime": fmt_time(role.create_time),
        "updateTime": fmt_time(role.update_time),
        "menuIds": menu_ids,
        "allowPermissions": allow_permissions,
        "denyPermissions": deny_permissions,
        "effectivePermissions": effective_permissions,
    }


def config_to_dict(config):
    return {
        "id": config.id,
        "configName": config.config_name,
        "configKey": config.config_key,
        "configValue": config.config_value,
        "remark": config.remark,
        "createTime": fmt_time(config.create_time),
        "updateTime": fmt_time(config.update_time),
    }


def dict_type_to_dict(dict_type):
    return {
        "id": dict_type.id,
        "dictName": dict_type.dict_name,
        "dictType": dict_type.dict_type,
        "status": dict_type.status,
        "remark": dict_type.remark,
        "createTime": fmt_time(dict_type.create_time),
        "updateTime": fmt_time(dict_type.update_time),
    }


def dict_data_to_dict(dict_data):
    return {
        "id": dict_data.id,
        "dictType": dict_data.dict_type,
        "dictLabel": dict_data.dict_label,
        "dictValue": dict_data.dict_value,
        "sort": dict_data.sort,
        "status": dict_data.status,
        "remark": dict_data.remark,
        "createTime": fmt_time(dict_data.create_time),
    }


def oper_log_to_dict(row):
    return {
        "id": row.id,
        "title": row.title,
        "businessType": row.business_type,
        "method": row.method,
        "requestUri": row.request_uri,
        "requestMethod": row.request_method,
        "operatorId": row.operator_id,
        "operatorName": row.operator_name,
        "operatorIp": row.operator_ip,
        "params": row.params,
        "status": row.status,
        "errorMsg": row.error_msg,
        "costMs": row.cost_ms,
        "createTime": fmt_time(row.create_time),
    }


def notice_to_dict(notice):
    return {
        "id": notice.id,
        "title": notice.title,
        "content": notice.content,
        "noticeType": notice.notice_type,
        "status": notice.status,
        "createBy": notice.create_by,
        "createTime": fmt_time(notice.create_time),
        "updateTime": fmt_time(notice.update_time),
    }


def page_result(records, total, page_num, page_size):
    return {
        "records": records,
        "total": total,
        "pageNum": page_num,
        "pageSize": page_size,
    }
