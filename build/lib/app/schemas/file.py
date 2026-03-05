"""
文件相关 Pydantic Schema（请求/响应模型）
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.config.constants import Classification, FileFormat, FileStatus


class FileUploadResponse(BaseModel):
    """文件上传响应"""
    id: str
    filename: str
    file_format: str
    file_size: int
    classification: str
    status: str
    uploaded_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class FileDetail(BaseModel):
    """文件详情"""
    id: str
    filename: str
    storage_path: str
    file_format: str
    file_size: int
    classification: str
    status: str
    error_message: Optional[str] = None
    chunk_count: Optional[int] = None
    uploaded_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FileListRequest(BaseModel):
    """文件列表查询参数"""
    page: int = Field(default=1, ge=1, description="页码")
    limit: int = Field(default=20, ge=1, le=100, description="每页数量")
    status: Optional[FileStatus] = Field(default=None, description="状态过滤")
    classification: Optional[Classification] = Field(default=None, description="密级过滤")
    file_format: Optional[FileFormat] = Field(default=None, description="格式过滤")
    filename: Optional[str] = Field(default=None, description="文件名模糊搜索")
