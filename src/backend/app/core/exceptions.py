"""
全局异常处理

统一错误响应格式，禁止泄露服务器内部信息。
"""

import logging
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppException(Exception):
    """
    业务异常基类
    用于在 service 层抛出，由全局异常处理器统一捕获。
    """

    def __init__(
        self,
        code: int,
        message: str,
        status_code: int = 400,
        data: Any = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.data = data
        super().__init__(message)


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """业务异常处理"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.code,
            "message": exc.message,
            "data": exc.data,
        },
    )


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    兜底异常处理
    禁止泄露堆栈信息、SQL 语句等内部细节。
    """
    logger.error(
        "未捕获异常",
        extra={
            "method": request.method,
            "path": str(request.url),
            "error": str(exc),
        },
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={
            "code": 50001,
            "message": "服务器内部错误",
            "data": None,
        },
    )
