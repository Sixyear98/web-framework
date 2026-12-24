from django.http import JsonResponse

from .exceptions import BusinessException


def parse_page_params(request):
    """解析 pageNum/pageSize，限制范围与 @Min/@Max 校验一致。"""
    try:
        page_num = int(request.GET.get("pageNum", 1))
    except (TypeError, ValueError):
        raise BusinessException("请求参数不合法")
    try:
        page_size = int(request.GET.get("pageSize", 10))
    except (TypeError, ValueError):
        raise BusinessException("请求参数不合法")
    if page_num < 1 or page_size < 1 or page_size > 200:
        raise BusinessException("请求参数不合法")
    return page_num, page_size


def offset_of(page_num: int, page_size: int) -> int:
    return (page_num - 1) * page_size


def optional_int(request, name: str):
    value = request.GET.get(name)
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        raise BusinessException("请求参数不合法")


def json_body(request, required: bool = True) -> dict:
    if not request.body:
        if required:
            raise BusinessException("请求参数不合法")
        return {}
    import json

    try:
        data = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise BusinessException("请求参数不合法")
    if not isinstance(data, dict):
        raise BusinessException("请求参数不合法")
    return data


def simple_response(data):
    return JsonResponse({"code": 0, "msg": "success", "data": data})
