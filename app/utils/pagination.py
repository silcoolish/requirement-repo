"""
分页工具函数
"""
from app.schemas.common import PaginationMeta


def make_pagination(total: int, page: int, limit: int) -> PaginationMeta:
    """创建分页元数据对象"""
    return PaginationMeta(total=total, page=page, limit=limit)
