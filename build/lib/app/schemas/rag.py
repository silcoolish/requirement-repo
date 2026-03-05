"""
RAG 问答相关 Pydantic Schema
"""
from typing import Optional

from pydantic import BaseModel, Field


class RagQueryRequest(BaseModel):
    """RAG 问答请求"""
    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    session_id: Optional[str] = Field(default=None, description="会话 ID")


class SourceDocument(BaseModel):
    """来源文档引用"""
    file_id: str
    filename: str
    chunk_index: int
    content_snippet: str
    classification: str
    score: float


class RagQueryResponse(BaseModel):
    """RAG 问答响应"""
    answer: str
    sources: list[SourceDocument] = []
    quality_score: float
    no_result: bool = False
    sensitive_hit: bool = False
    sensitive_hint: Optional[str] = None
    session_id: Optional[str] = None
