"""
屏蔽词和敏感词 Pydantic Schema
"""
from typing import Optional

from pydantic import BaseModel, Field


class BlockedWordCreate(BaseModel):
    """创建屏蔽词请求"""
    word: str = Field(..., min_length=1, max_length=200, description="屏蔽词")
    replacement: str = Field(default="***", max_length=200, description="替换文本")
    is_active: bool = Field(default=True, description="是否启用")


class BlockedWordResponse(BaseModel):
    """屏蔽词响应"""
    id: int
    word: str
    replacement: str
    is_active: bool

    class Config:
        from_attributes = True


class SensitiveWordCreate(BaseModel):
    """创建敏感词请求"""
    word: str = Field(..., min_length=1, max_length=200, description="敏感词")
    hint: Optional[str] = Field(
        default="您的输入包含敏感词，请修改后重试。",
        max_length=500,
        description="触发提示",
    )
    is_active: bool = Field(default=True, description="是否启用")


class SensitiveWordResponse(BaseModel):
    """敏感词响应"""
    id: int
    word: str
    hint: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


class WordImportRequest(BaseModel):
    """批量导入词汇请求"""
    words: list[str] = Field(..., min_length=1, description="词汇列表")
