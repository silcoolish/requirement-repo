"""
屏蔽词和敏感词 ORM 模型
屏蔽词：用于过滤 LLM 生成的回复内容
敏感词：用于检测用户输入，命中时给出友好提示
"""
from typing import Optional

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class BlockedWord(Base, TimestampMixin):
    """屏蔽词模型：LLM 生成内容中的屏蔽词"""

    __tablename__ = "blocked_words"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 屏蔽词
    word: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)

    # 替换文本（默认用 *** 替换）
    replacement: Mapped[str] = mapped_column(String(200), nullable=False, default="***")

    # 是否启用
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class SensitiveWord(Base, TimestampMixin):
    """敏感词模型：用户输入检测"""

    __tablename__ = "sensitive_words"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 敏感词
    word: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)

    # 触发时的提示信息
    hint: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        default="您的输入包含敏感词，请修改后重试。",
    )

    # 是否启用
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
