"""
文件记录 ORM 模型
对应数据库 files 表，记录上传文件的元数据和解析状态
"""
from typing import Optional

from sqlalchemy import BigInteger, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, generate_uuid


class File(Base, TimestampMixin):
    """文件记录模型"""

    __tablename__ = "files"

    # 主键：UUID 字符串
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=generate_uuid,
    )

    # 原始文件名
    filename: Mapped[str] = mapped_column(String(512), nullable=False)

    # MinIO 对象路径（bucket/key 格式）
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)

    # 文件格式：pdf / docx / doc / md
    file_format: Mapped[str] = mapped_column(String(20), nullable=False)

    # 文件大小（字节）
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)

    # 密级：unclassified / secret / confidential
    classification: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="unclassified",
    )

    # 处理状态：uploaded / parsing / parsed / parse_failed
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="uploaded",
    )

    # 解析失败原因（nullable）
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # 成功入库的分块数（nullable）
    chunk_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # 上传者的外部用户 ID（来自 JWT，字符串存储，无外键约束）
    uploaded_by: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
