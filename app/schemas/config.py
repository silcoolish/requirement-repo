"""
系统配置相关 Pydantic Schema
"""
from typing import Any, Optional

from pydantic import BaseModel, Field


class ConfigItem(BaseModel):
    """单条配置项"""
    id: int
    config_key: str
    config_value: Optional[Any] = None
    value_type: str
    description: Optional[str] = None
    category: str
    is_sensitive: bool = False

    class Config:
        from_attributes = True


class ConfigUpdateRequest(BaseModel):
    """更新单条配置请求"""
    config_value: Any = Field(..., description="新配置值")
    description: Optional[str] = Field(default=None, description="配置描述")


class ConfigBatchUpdateRequest(BaseModel):
    """批量更新配置请求"""
    configs: dict[str, Any] = Field(..., description="配置键值对字典")
