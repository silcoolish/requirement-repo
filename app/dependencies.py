"""
全局依赖注入
提供数据库 Session、当前用户等常用依赖
"""
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.session import get_db
from app.schemas.current_user import CurrentUser


async def get_current_user(request: Request) -> Optional[CurrentUser]:
    """
    获取当前用户（可选认证）
    未认证请求返回 None，适用于部分接口
    """
    return getattr(request.state, "current_user", None)


async def require_auth(
    current_user: Optional[CurrentUser] = Depends(get_current_user),
) -> CurrentUser:
    """
    要求已认证用户
    未认证时返回 401
    """
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供有效的认证 Token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user


async def require_admin(
    current_user: CurrentUser = Depends(require_auth),
) -> CurrentUser:
    """
    要求管理员权限
    非管理员返回 403
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限",
        )
    return current_user
