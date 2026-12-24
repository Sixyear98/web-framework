from .constants import ResultCode


class BusinessException(Exception):
    """业务异常：携带业务码与提示信息，由 endpoint 装饰器翻译为统一响应体。"""

    def __init__(self, message: str, code: int = None):
        super().__init__(message)
        self.message = message
        if code is None:
            code = ResultCode.BAD_REQUEST[0]
        self.code = code

    @classmethod
    def of_key(cls, result_code, message: str):
        return cls(message, code=result_code[0])
