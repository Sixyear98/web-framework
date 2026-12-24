"""参数配置接口：/system/config/**。"""

from .. import responses, services
from ..constants import ResultCode
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..models import SysConfig
from ..pagination import json_body, offset_of, parse_page_params
from ..serializers import config_to_dict, page_result


@endpoint(("GET",), permission="system:config:list")
def page_view(request):
    page_num, page_size = parse_page_params(request)
    config_name = (request.GET.get("configName") or "").strip()
    queryset = SysConfig.objects.all()
    if config_name:
        queryset = queryset.filter(config_name__contains=config_name)
    total = queryset.count()
    offset = offset_of(page_num, page_size)
    records = list(queryset.order_by("-id")[offset : offset + page_size])
    return responses.success(
        page_result(
            [config_to_dict(item) for item in records], total, page_num, page_size
        )
    )


@endpoint(("GET",), permission="system:config:list")
def detail_view(request, config_id: int):
    config = SysConfig.objects.filter(id=config_id).first()
    if config is None:
        raise BusinessException("参数不存在", code=ResultCode.NOT_FOUND[0])
    return responses.success(config_to_dict(config))


@endpoint(("POST",), permission="system:config:add", log=("参数配置", "INSERT"))
def create_view(request):
    body = json_body(request)
    if (
        not body.get("configName")
        or not body.get("configKey")
        or body.get("configValue") is None
    ):
        raise BusinessException("请求参数不合法")
    if SysConfig.objects.filter(config_key=body["configKey"]).exists():
        raise BusinessException("参数键名已存在")
    SysConfig.objects.create(
        config_name=body["configName"],
        config_key=body["configKey"],
        config_value=str(body["configValue"]),
        remark=body.get("remark"),
    )
    return responses.success()


@endpoint(("PUT",), permission="system:config:edit", log=("参数配置", "UPDATE"))
def update_view(request):
    body = json_body(request)
    config_id = body.get("id")
    if config_id is None:
        raise BusinessException("请求参数不合法")
    if not SysConfig.objects.filter(id=config_id).exists():
        raise BusinessException("参数不存在", code=ResultCode.NOT_FOUND[0])
    services.update_non_null(
        SysConfig,
        int(config_id),
        body,
        {
            "configName": "config_name",
            "configValue": "config_value",
            "remark": "remark",
        },
    )
    return responses.success()


@endpoint(("DELETE",), permission="system:config:remove", log=("参数配置", "DELETE"))
def delete_view(request, config_id: int):
    if not SysConfig.objects.filter(id=config_id).exists():
        raise BusinessException("参数不存在", code=ResultCode.NOT_FOUND[0])
    SysConfig.objects.filter(id=config_id).delete()
    return responses.success()
