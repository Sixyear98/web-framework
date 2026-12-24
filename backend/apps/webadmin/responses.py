from django.http import JsonResponse

from .constants import ResultCode


def success(data=None) -> JsonResponse:
    return JsonResponse({"code": 0, "msg": "success", "data": data})


def failure(code: int, msg: str, http_status: int = 200) -> JsonResponse:
    return JsonResponse({"code": code, "msg": msg, "data": None}, status=http_status)


def failure_rc(
    result_code, msg: str | None = None, http_status: int = 200
) -> JsonResponse:
    code, default_msg = result_code
    return failure(code, default_msg if msg is None else msg, http_status)


def forbidden(msg: str | None = None) -> JsonResponse:
    code, default_msg = ResultCode.FORBIDDEN
    return failure(code, default_msg if msg is None else msg, http_status=403)


def unauthorized(msg: str | None = None) -> JsonResponse:
    code, default_msg = ResultCode.UNAUTHORIZED
    return failure(code, default_msg if msg is None else msg, http_status=401)
