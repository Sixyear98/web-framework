"""后台发布接口：/system/release/**。"""

from .. import release_service, responses
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..pagination import json_body


@endpoint(("GET",), permission="system:release:list")
def info_view(request):
    return responses.success(release_service.repo_info())


@endpoint(("POST",), permission="system:release:execute", log=("后台发布", "RELEASE"))
def start_view(request):
    body = json_body(request)
    branch = str(body.get("branch") or "").strip()
    try:
        result = release_service.start_task(branch, request.auth_user.username)
    except release_service.ReleaseError as exc:
        raise BusinessException(str(exc))
    return responses.success(result)


@endpoint(("GET",), permission="system:release:list")
def current_view(request):
    return responses.success(release_service.current_snapshot())


@endpoint(("GET",), permission="system:release:list")
def task_view(request, task_id: str):
    try:
        offset = int(request.GET.get("offset", 0))
    except (TypeError, ValueError):
        offset = 0
    snapshot = release_service.task_snapshot(task_id, offset)
    if snapshot is None:
        raise BusinessException("发布任务不存在或已过期")
    return responses.success(snapshot)
