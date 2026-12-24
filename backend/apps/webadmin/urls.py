from django.urls import path

from . import responses
from .views import auth, business, config, dict, log, menu, monitor, release, role, user


def dispatch(**handlers):
    """同一路径按 HTTP 方法分发到各自带装饰器的视图。"""

    def view(request, *args, **kwargs):
        handler = handlers.get(request.method)
        if handler is None:
            return responses.failure(400, "请求方法不支持")
        return handler(request, *args, **kwargs)

    return view


urlpatterns = [
    # 认证
    path("auth/captcha", auth.captcha_view),
    path("auth/login", auth.login_view),
    path("auth/logout", auth.logout_view),
    # 用户
    path("system/user/page", user.page_view),
    path("system/user", dispatch(POST=user.create_view, PUT=user.update_view)),
    path(
        "system/user/<int:user_id>",
        dispatch(GET=user.detail_view, DELETE=user.delete_view),
    ),
    # 角色
    path("system/role/types", role.type_list_view),
    path("system/role/list", role.list_view),
    path("system/role/page", role.page_view),
    path("system/role", dispatch(POST=role.create_view, PUT=role.update_view)),
    path(
        "system/role/<int:role_id>",
        dispatch(GET=role.detail_view, DELETE=role.delete_view),
    ),
    # 菜单
    path("system/menu/tree", menu.tree_view),
    path("system/menu/routes", menu.routes_view),
    path("system/menu", dispatch(POST=menu.create_view, PUT=menu.update_view)),
    path("system/menu/<int:menu_id>", menu.delete_view),
    # 参数配置
    path("system/config/page", config.page_view),
    path("system/config", dispatch(POST=config.create_view, PUT=config.update_view)),
    path(
        "system/config/<int:config_id>",
        dispatch(GET=config.detail_view, DELETE=config.delete_view),
    ),
    # 字典类型
    path("system/dict/type/page", dict.type_page_view),
    path(
        "system/dict/type",
        dispatch(POST=dict.type_create_view, PUT=dict.type_update_view),
    ),
    path(
        "system/dict/type/<int:type_id>",
        dispatch(GET=dict.type_detail_view, DELETE=dict.type_delete_view),
    ),
    # 字典数据
    path("system/dict/data/options/<str:dict_type>", dict.data_options_view),
    path("system/dict/data/page", dict.data_page_view),
    path(
        "system/dict/data",
        dispatch(POST=dict.data_create_view, PUT=dict.data_update_view),
    ),
    path("system/dict/data/<int:data_id>", dict.data_delete_view),
    # 操作日志
    path("system/log/page", log.page_view),
    # 后台发布
    path("system/release/info", release.info_view),
    path("system/release/start", release.start_view),
    path("system/release/current", release.current_view),
    path("system/release/task/<str:task_id>", release.task_view),
    # 公告管理
    path("business/notice/page", business.page_view),
    path("business/notice/export", business.export_view),
    path("business/notice/import", business.import_view),
    path(
        "business/notice", dispatch(POST=business.create_view, PUT=business.update_view)
    ),
    path(
        "business/notice/<int:notice_id>",
        dispatch(GET=business.detail_view, DELETE=business.delete_view),
    ),
    # 监控
    path("monitor/online", monitor.online_list_view),
    path("monitor/online/<str:user_id>", monitor.online_force_logout_view),
    path("monitor/server", monitor.server_info_view),
    path("actuator/health", monitor.health_view),
]
