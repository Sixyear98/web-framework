"""统一业务码与 Redis key 约定。"""


class ResultCode:
    SUCCESS = (0, "success")
    FAILURE = (500, "系统繁忙，请稍后重试")
    BAD_REQUEST = (400, "请求参数不合法")
    UNAUTHORIZED = (401, "未登录或登录已过期")
    FORBIDDEN = (403, "没有权限执行该操作")
    NOT_FOUND = (404, "请求的资源不存在")


REDIS_CAPTCHA_PREFIX = "web:captcha:"
REDIS_TOKEN_BLACKLIST_PREFIX = "web:token:blacklist:"
REDIS_ONLINE_USER_PREFIX = "web:online:"

CAPTCHA_TTL_SECONDS = 120
