"""
JWT 验证中间件
从请求头中提取并验证外部用户管理服务签发的 JWT
将解析出的 CurrentUser 注入请求 state
"""
import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.security.jwt import get_jwt_verifier

logger = structlog.get_logger(__name__)

# 不需要认证的路径白名单
PUBLIC_PATHS = {
    "/",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
}


class AuthMiddleware(BaseHTTPMiddleware):
    """
    JWT 认证中间件
    解析 Authorization Bearer Token，将用户信息注入 request.state.current_user
    公开路径不强制要求 Token
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # 公开路径跳过认证
        if request.url.path in PUBLIC_PATHS or request.url.path.startswith("/docs"):
            return await call_next(request)

        # 提取 Authorization 头
        auth_header = request.headers.get("Authorization", "")
        current_user = None

        if auth_header.startswith("Bearer "):
            token = auth_header[7:]  # 移除 "Bearer " 前缀
            verifier = get_jwt_verifier()
            current_user = verifier.decode(token)
            if current_user:
                structlog.contextvars.bind_contextvars(user_id=current_user.user_id)

        # 将用户信息注入请求状态（None 表示未认证）
        request.state.current_user = current_user

        return await call_next(request)
