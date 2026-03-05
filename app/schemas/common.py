"""
统一 API 响应信封和分页元数据
所有接口使用统一的响应格式
"""
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginationMeta(BaseModel):
    """分页元数据"""
    total: int = 0
    page: int = 1
    limit: int = 20


class ApiResponse(BaseModel, Generic[T]):
    """统一 API 响应信封"""
    success: bool = True
    data: Optional[T] = None
    error: Optional[str] = None
    meta: Optional[PaginationMeta] = None

    @classmethod
    def ok(cls, data: T = None, meta: Optional[PaginationMeta] = None) -> "ApiResponse[T]":
        """成功响应"""
        return cls(success=True, data=data, meta=meta)

    @classmethod
    def fail(cls, error: str) -> "ApiResponse[None]":
        """失败响应"""
        return cls(success=False, data=None, error=error)
