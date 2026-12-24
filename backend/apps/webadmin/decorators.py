"""统一接口装饰器：方法/权限校验、异常翻译、操作日志记录。"""

import functools
import json
import logging
import time

from django.db import IntegrityError
from django.http import JsonResponse

from . import responses
from .constants import ResultCode
from .exceptions import BusinessException
from .models import SysOperLog

logger = logging.getLogger(__name__)


def _request_params(request):
    """尽量还原 Java 侧 `@Log` 记录的入参（JSON 数组文本）。"""
    try:
        content_type = (request.content_type or "").lower()
        if "multipart/form-data" in content_type:
            files = list(getattr(request, "FILES", {}).keys())
            return json.dumps(files, ensure_ascii=False)
        if request.body:
            try:
                payload = json.loads(request.body.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                payload = request.body.decode("utf-8", errors="replace")
            return json.dumps([payload], ensure_ascii=False)
        if request.GET:
            return json.dumps([dict(request.GET)], ensure_ascii=False)
    except Exception:  # noqa: BLE001 日志参数序列化失败不影响业务
        pass
    return None


def _save_oper_log(request, title, business_type, method, status, error_msg, cost_ms):
    try:
        user = getattr(request, "auth_user", None)
        SysOperLog.objects.create(
            title=title,
            business_type=business_type,
            method=method,
            request_uri=request.path,
            request_method=request.method,
            operator_id=user.user_id if user else None,
            operator_name=user.username if user else None,
            operator_ip=request.META.get("REMOTE_ADDR"),
            params=_request_params(request),
            status=status,
            error_msg=error_msg,
            cost_ms=int(cost_ms),
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("操作日志写入失败: %s", exc)


def endpoint(methods, permission=None, log=None, public=False):
    """接口装饰器。

    :param methods: 允许的 HTTP 方法集合，如 ("GET",)
    :param permission: 需要的权限码，如 "system:user:list"（None 表示仅需登录）
    :param log: (标题, 业务类型) 元组，提供时自动写 sys_oper_log
    :param public: 公开接口（无需登录，如登录/验证码/健康检查）
    """
    if isinstance(methods, str):
        methods = (methods,)

    def decorator(view):
        @functools.wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.method not in methods:
                return responses.failure(ResultCode.BAD_REQUEST[0], "请求方法不支持")
            user = getattr(request, "auth_user", None)
            if not public:
                if user is None:
                    return responses.unauthorized()
                if permission and not user.has_permission(permission):
                    return responses.forbidden()

            start = time.perf_counter()
            status = 1
            error_msg = None
            try:
                return view(request, *args, **kwargs)
            except BusinessException as exc:
                status = 0
                error_msg = exc.message
                return responses.failure(exc.code, exc.message)
            except IntegrityError as exc:
                status = 0
                error_msg = str(exc)
                return responses.failure(
                    ResultCode.BAD_REQUEST[0], "数据已存在，请勿重复提交"
                )
            except Exception as exc:  # noqa: BLE001
                status = 0
                error_msg = str(exc)
                logger.exception("未捕获异常: %s", request.path)
                return responses.failure(ResultCode.FAILURE[0], ResultCode.FAILURE[1])
            finally:
                if log:
                    title, business_type = log
                    method_name = f"{view.__module__}.{view.__name__}"
                    _save_oper_log(
                        request,
                        title,
                        business_type,
                        method_name,
                        status,
                        error_msg,
                        (time.perf_counter() - start) * 1000,
                    )

        return wrapped

    return decorator
