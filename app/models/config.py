"""
系统配置 KV ORM 模型
对应数据库 system_config 表，支持运行时动态配置
"""
from typing import Optional

from sqlalchemy import Boolean, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class SystemConfig(Base, TimestampMixin):
    """系统配置键值对模型"""

    __tablename__ = "system_config"

    __table_args__ = (
        UniqueConstraint("config_key", name="uq_system_config_key"),
    )

    # 主键：自增整数
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 配置键（如 retrieval.rerank.enabled）
    config_key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)

    # 配置值（JSON 序列化存储）
    config_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # 值类型：string / int / float / bool / json
    value_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="string",
    )

    # 配置描述
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # 配置分类：file / retrieval / llm / system
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="system")

    # 是否为敏感配置（敏感配置不在列表中展示值）
    is_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
