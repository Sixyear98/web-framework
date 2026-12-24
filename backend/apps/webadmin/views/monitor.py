"""监控接口：/monitor/online/**、/monitor/server、/actuator/health。"""

import os
import platform
import threading
import time

import psutil
from django.db import connection
from django.http import JsonResponse

from .. import jwt_auth, redis_client, responses
from ..constants import REDIS_ONLINE_USER_PREFIX
from ..decorators import endpoint

START_TIME = time.time()


@endpoint(("GET",), permission="monitor:online:list")
def online_list_view(request):
    keys = redis_client.keys(REDIS_ONLINE_USER_PREFIX + "*")
    prefix_len = len(REDIS_ONLINE_USER_PREFIX)
    return responses.success(sorted(key[prefix_len:] for key in keys))


@endpoint(("DELETE",), permission="monitor:online:forceLogout")
def online_force_logout_view(request, user_id: str):
    redis_client.delete(REDIS_ONLINE_USER_PREFIX + user_id)
    return responses.success()


@endpoint(("GET",), permission="monitor:server:view")
def server_info_view(request):
    memory = psutil.virtual_memory()
    process_memory = psutil.Process().memory_info().rss
    try:
        load_average = os.getloadavg()[0]
    except (AttributeError, OSError):
        load_average = -1.0
    import django

    data = {
        "availableProcessors": os.cpu_count() or 1,
        "systemLoadAverage": load_average,
        "jvmUsedMemory": process_memory,
        "jvmMaxMemory": memory.total,
        "jvmTotalMemory": process_memory,
        "threadCount": threading.active_count(),
        "peakThreadCount": threading.active_count(),
        "uptimeMillis": int((time.time() - START_TIME) * 1000),
        "jvmVersion": f"Python {platform.python_version()} / Django {django.get_version()}",
        "osName": platform.system(),
    }
    return responses.success(data)


@endpoint(("GET",), public=True)
def health_view(request):
    components = {}
    overall_up = True

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        components["database"] = {"status": "UP"}
    except Exception as exc:  # noqa: BLE001
        overall_up = False
        components["database"] = {"status": "DOWN", "details": {"error": str(exc)}}

    try:
        redis_client.ping()
        components["redis"] = {"status": "UP"}
    except Exception as exc:  # noqa: BLE001
        overall_up = False
        components["redis"] = {"status": "DOWN", "details": {"error": str(exc)}}

    component_up = all(item["status"] == "UP" for item in components.values())
    status = "UP" if overall_up and component_up else "DOWN"
    return JsonResponse(
        {"status": status, "components": components},
        status=200 if status == "UP" else 503,
    )
