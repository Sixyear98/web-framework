"""公告管理接口：/business/notice/**（含 Excel 导入导出）。"""

import io
from urllib.parse import quote

from django.http import HttpResponse
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter

from .. import responses
from ..constants import ResultCode
from ..decorators import endpoint
from ..exceptions import BusinessException
from ..models import SysNotice
from ..pagination import json_body, offset_of, optional_int, parse_page_params
from ..serializers import notice_to_dict, page_result

EXPORT_HEADERS = ["标题", "内容", "类型", "状态"]


def _base_queryset(request):
    queryset = SysNotice.objects.filter(deleted=0)
    title = (request.GET.get("title") or "").strip()
    status = optional_int(request, "status")
    if title:
        queryset = queryset.filter(title__contains=title)
    if status is not None:
        queryset = queryset.filter(status=status)
    return queryset


@endpoint(("GET",), permission="business:notice:list")
def page_view(request):
    page_num, page_size = parse_page_params(request)
    queryset = _base_queryset(request)
    total = queryset.count()
    offset = offset_of(page_num, page_size)
    records = list(queryset.order_by("-id")[offset : offset + page_size])
    return responses.success(
        page_result(
            [notice_to_dict(item) for item in records], total, page_num, page_size
        )
    )


@endpoint(("GET",), permission="business:notice:list")
def detail_view(request, notice_id: int):
    notice = SysNotice.objects.filter(id=notice_id, deleted=0).first()
    if notice is None:
        raise BusinessException("公告不存在", code=ResultCode.NOT_FOUND[0])
    return responses.success(notice_to_dict(notice))


@endpoint(("POST",), permission="business:notice:add", log=("公告管理", "INSERT"))
def create_view(request):
    body = json_body(request)
    if not body.get("title"):
        raise BusinessException("请求参数不合法")
    SysNotice.objects.create(
        title=body["title"],
        content=body.get("content"),
        notice_type=1 if body.get("noticeType") is None else int(body["noticeType"]),
        status=1 if body.get("status") is None else int(body["status"]),
        create_by=body.get("createBy"),
        deleted=0,
    )
    return responses.success()


@endpoint(("PUT",), permission="business:notice:edit", log=("公告管理", "UPDATE"))
def update_view(request):
    body = json_body(request)
    notice_id = body.get("id")
    if notice_id is None:
        raise BusinessException("请求参数不合法")
    changes = {}
    mapping = {
        "title": "title",
        "content": "content",
        "noticeType": "notice_type",
        "status": "status",
    }
    for json_key, column in mapping.items():
        if json_key in body and body[json_key] is not None:
            changes[column] = body[json_key]
    if changes:
        SysNotice.objects.filter(id=notice_id, deleted=0).update(**changes)
    return responses.success()


@endpoint(("DELETE",), permission="business:notice:remove", log=("公告管理", "DELETE"))
def delete_view(request, notice_id: int):
    SysNotice.objects.filter(id=notice_id).update(deleted=1)
    return responses.success()


@endpoint(("GET",), permission="business:notice:export", log=("公告管理", "EXPORT"))
def export_view(request):
    records = list(_base_queryset(request).order_by("-id"))
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Sheet1"
    sheet.append(EXPORT_HEADERS)
    for notice in records:
        sheet.append(
            [
                notice.title or "",
                notice.content or "",
                "通知" if notice.notice_type == 1 else "公告",
                "正常" if notice.status == 1 else "关闭",
            ]
        )
    for col in range(1, len(EXPORT_HEADERS) + 1):
        sheet.column_dimensions[get_column_letter(col)].width = 24
    buffer = io.BytesIO()
    workbook.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = (
        "attachment;filename=" + quote("公告列表") + ".xlsx"
    )
    return response


@endpoint(("POST",), permission="business:notice:import", log=("公告管理", "IMPORT"))
def import_view(request):
    upload = request.FILES.get("file")
    if upload is None:
        raise BusinessException("请求参数不合法")
    try:
        workbook = load_workbook(upload, read_only=True, data_only=True)
    except Exception:  # noqa: BLE001
        raise BusinessException("导入文件格式不正确")
    sheet = workbook.active
    notices = []
    for row in sheet.iter_rows(min_row=2, values_only=True):
        cells = [_cell_text(value) for value in row]
        if not any(cells):
            continue
        if len(cells) < 2 or not cells[0].strip():
            raise BusinessException("导入数据格式不正确：标题不能为空")
        notice = SysNotice(
            title=cells[0].strip(),
            content=cells[1] if len(cells) > 1 else None,
            notice_type=2 if (len(cells) > 2 and cells[2] == "公告") else 1,
            status=0 if (len(cells) > 3 and cells[3] == "关闭") else 1,
            create_by="import",
            deleted=0,
        )
        notices.append(notice)
    workbook.close()
    if not notices:
        raise BusinessException("导入文件不包含有效数据")
    SysNotice.objects.bulk_create(notices)
    return responses.success(len(notices))


def _cell_text(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)
