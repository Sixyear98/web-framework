"""字典管理接口：/system/dict/type/** 与 /system/dict/data/**。"""

from .. import responses, services
from ..constants import ResultCode
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..models import SysDictData, SysDictType
from ..pagination import json_body, offset_of, parse_page_params
from ..serializers import dict_data_to_dict, dict_type_to_dict, page_result


# ---------------------------------------------------------------------------
# 字典类型
# ---------------------------------------------------------------------------
@endpoint(("GET",), permission="system:dict:list")
def type_page_view(request):
    page_num, page_size = parse_page_params(request)
    dict_name = (request.GET.get("dictName") or "").strip()
    queryset = SysDictType.objects.all()
    if dict_name:
        queryset = queryset.filter(dict_name__contains=dict_name)
    total = queryset.count()
    offset = offset_of(page_num, page_size)
    records = list(queryset.order_by("-id")[offset : offset + page_size])
    return responses.success(
        page_result(
            [dict_type_to_dict(item) for item in records], total, page_num, page_size
        )
    )


@endpoint(("GET",), permission="system:dict:list")
def type_detail_view(request, type_id: int):
    item = SysDictType.objects.filter(id=type_id).first()
    if item is None:
        raise BusinessException("字典类型不存在", code=ResultCode.NOT_FOUND[0])
    return responses.success(dict_type_to_dict(item))


@endpoint(("POST",), permission="system:dict:add", log=("字典管理", "INSERT"))
def type_create_view(request):
    body = json_body(request)
    if not body.get("dictName") or not body.get("dictType"):
        raise BusinessException("请求参数不合法")
    SysDictType.objects.create(
        dict_name=body["dictName"],
        dict_type=body["dictType"],
        status=1 if body.get("status") is None else int(body["status"]),
        remark=body.get("remark"),
    )
    return responses.success()


@endpoint(("PUT",), permission="system:dict:edit", log=("字典管理", "UPDATE"))
def type_update_view(request):
    body = json_body(request)
    type_id = body.get("id")
    if type_id is None:
        raise BusinessException("请求参数不合法")
    services.update_non_null(
        SysDictType,
        int(type_id),
        body,
        {
            "dictName": "dict_name",
            "dictType": "dict_type",
            "status": "status",
            "remark": "remark",
        },
    )
    return responses.success()


@endpoint(("DELETE",), permission="system:dict:remove", log=("字典管理", "DELETE"))
def type_delete_view(request, type_id: int):
    SysDictType.objects.filter(id=type_id).delete()
    return responses.success()


# ---------------------------------------------------------------------------
# 字典数据
# ---------------------------------------------------------------------------
@endpoint(("GET",))
def data_options_view(request, dict_type: str):
    items = SysDictData.objects.filter(dict_type=dict_type, status=1).order_by(
        "sort", "id"
    )
    return responses.success([dict_data_to_dict(item) for item in items])


@endpoint(("GET",), permission="system:dict:list")
def data_page_view(request):
    page_num, page_size = parse_page_params(request)
    dict_type = (request.GET.get("dictType") or "").strip()
    queryset = SysDictData.objects.all()
    if dict_type:
        queryset = queryset.filter(dict_type=dict_type)
    total = queryset.count()
    offset = offset_of(page_num, page_size)
    records = list(queryset.order_by("sort", "id")[offset : offset + page_size])
    return responses.success(
        page_result(
            [dict_data_to_dict(item) for item in records], total, page_num, page_size
        )
    )


@endpoint(("POST",), permission="system:dict:add", log=("字典管理", "INSERT"))
def data_create_view(request):
    body = json_body(request)
    if (
        not body.get("dictType")
        or not body.get("dictLabel")
        or body.get("dictValue") is None
    ):
        raise BusinessException("请求参数不合法")
    SysDictData.objects.create(
        dict_type=body["dictType"],
        dict_label=body["dictLabel"],
        dict_value=str(body["dictValue"]),
        sort=0 if body.get("sort") is None else int(body["sort"]),
        status=1 if body.get("status") is None else int(body["status"]),
        remark=body.get("remark"),
    )
    return responses.success()


@endpoint(("PUT",), permission="system:dict:edit", log=("字典管理", "UPDATE"))
def data_update_view(request):
    body = json_body(request)
    data_id = body.get("id")
    if data_id is None:
        raise BusinessException("请求参数不合法")
    services.update_non_null(
        SysDictData,
        int(data_id),
        body,
        {
            "dictLabel": "dict_label",
            "dictValue": "dict_value",
            "sort": "sort",
            "status": "status",
            "remark": "remark",
        },
    )
    return responses.success()


@endpoint(("DELETE",), permission="system:dict:remove", log=("字典管理", "DELETE"))
def data_delete_view(request, data_id: int):
    SysDictData.objects.filter(id=data_id).delete()
    return responses.success()
