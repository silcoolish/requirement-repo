"""
请求日志中间件
记录每次 HTTP 请求的基本信息（路径、方法、状态码、耗时）
"""
import time
import uuid

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = structlog.get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """HTTP 请求/响应日志中间件"""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = str(uuid.uuid4())
        start_time = time.monotonic()

        # 绑定请求 ID 到结构化日志上下文
        structlog.contextvars.bind_contextvars(request_id=request_id)

        try:
            response = await call_next(request)
        except Exception as exc:
            elapsed = time.monotonic() - start_time
            logger.error(
                "Request failed with exception",
                method=request.method,
                path=request.url.path,
                elapsed_ms=round(elapsed * 1000, 2),
                error=str(exc),
            )
            raise

        elapsed = time.monotonic() - start_time
        logger.info(
            "Request completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            elapsed_ms=round(elapsed * 1000, 2),
            client_ip=request.client.host if request.client else None,
        )

        # 在响应头中添加 request_id 便于追踪
        response.headers["X-Request-ID"] = request_id

        # 清理上下文
        structlog.contextvars.clear_contextvars()

        return response
