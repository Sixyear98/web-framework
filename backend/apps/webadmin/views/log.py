"""操作日志查询接口：/system/log/page。"""

from .. import responses
from ..decorators import endpoint
from ..models import SysOperLog
from ..pagination import offset_of, optional_int, parse_page_params
from ..serializers import oper_log_to_dict, page_result


@endpoint(("GET",), permission="system:log:list")
def page_view(request):
    page_num, page_size = parse_page_params(request)
    title = (request.GET.get("title") or "").strip()
    status = optional_int(request, "status")
    queryset = SysOperLog.objects.all()
    if title:
        queryset = queryset.filter(title__contains=title)
    if status is not None:
        queryset = queryset.filter(status=status)
    total = queryset.count()
    offset = offset_of(page_num, page_size)
    records = list(queryset.order_by("-id")[offset : offset + page_size])
    return responses.success(
        page_result(
            [oper_log_to_dict(item) for item in records], total, page_num, page_size
        )
    )
