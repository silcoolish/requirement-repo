"""
操作日志 ORM 模型
记录用户操作审计日志，user_id 为外部用户服务的用户 ID 字符串
"""
from typing import Optional

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class OperationLog(Base, TimestampMixin):
    """操作日志模型"""

    __tablename__ = "operation_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 操作者用户 ID（来自外部用户服务的 JWT，字符串存储，无外键约束）
    user_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # 操作动作（如 upload_file, delete_file, rag_query）
    action: Mapped[str] = mapped_column(String(100), nullable=False)

    # 操作资源类型（如 file, config, word）
    resource_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # 操作资源 ID
    resource_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # 请求数据（JSON 字符串，脱敏后存储）
    request_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # 响应状态码
    response_status: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # 客户端 IP
    ip: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
