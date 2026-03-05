"""
当前用户 Pydantic 模型
从外部用户管理服务的 JWT 解析，非 ORM 模型
预留扩展字段，便于后续对接用户详情接口
"""
from typing import Optional

from pydantic import BaseModel


class CurrentUser(BaseModel):
    """当前登录用户信息（从外部 JWT 解析）"""

    # 外部用户管理服务中的用户 ID
    user_id: str

    # 用户权限级别（密级）：unclassified / secret / confidential
    permission: str = "unclassified"

    # 用户名（JWT 中可选字段）
    username: Optional[str] = None

    # 是否为管理员（从 JWT claims 中读取）
    is_admin: bool = False

    # 预留扩展字段：由外部用户服务提供的额外信息（如部门、角色等）
    extra_claims: Optional[dict] = None
