"""初始数据库 Schema

Revision ID: 0001
Revises:
Create Date: 2026-03-04

创建所有初始表（无 users 表，用户管理由外部服务负责）
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """创建所有初始表"""

    # ---- files 表：文件记录 ----
    op.create_table(
        "files",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("storage_path", sa.String(1024), nullable=False),
        sa.Column("file_format", sa.String(20), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column(
            "classification",
            sa.String(20),
            nullable=False,
            server_default="unclassified",
        ),
        sa.Column("status", sa.String(30), nullable=False, server_default="uploaded"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("chunk_count", sa.Integer(), nullable=True),
        # 外部用户服务的用户 ID，字符串存储，无外键约束
        sa.Column("uploaded_by", sa.String(200), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        ),
    )

    # ---- system_config 表：系统配置 KV ----
    op.create_table(
        "system_config",
        sa.Column(
            "id", sa.Integer(), primary_key=True, autoincrement=True
        ),
        sa.Column("config_key", sa.String(200), nullable=False),
        sa.Column("config_value", sa.Text(), nullable=True),
        sa.Column(
            "value_type", sa.String(20), nullable=False, server_default="string"
        ),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column(
            "category", sa.String(100), nullable=False, server_default="system"
        ),
        sa.Column(
            "is_sensitive", sa.Boolean(), nullable=False, server_default="0"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint("config_key", name="uq_system_config_key"),
    )
    op.create_index("ix_system_config_key", "system_config", ["config_key"])

    # ---- blocked_words 表：屏蔽词 ----
    op.create_table(
        "blocked_words",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("word", sa.String(200), nullable=False, unique=True),
        sa.Column(
            "replacement", sa.String(200), nullable=False, server_default="***"
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        ),
    )

    # ---- sensitive_words 表：敏感词 ----
    op.create_table(
        "sensitive_words",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("word", sa.String(200), nullable=False, unique=True),
        sa.Column("hint", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        ),
    )

    # ---- operation_logs 表：操作日志 ----
    op.create_table(
        "operation_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        # 外部用户服务的用户 ID，字符串存储，无外键约束
        sa.Column("user_id", sa.String(200), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(50), nullable=True),
        sa.Column("resource_id", sa.String(100), nullable=True),
        sa.Column("request_data", sa.Text(), nullable=True),
        sa.Column("response_status", sa.Integer(), nullable=True),
        sa.Column("ip", sa.String(50), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "ix_operation_logs_user_id", "operation_logs", ["user_id"]
    )
    op.create_index(
        "ix_operation_logs_created_at", "operation_logs", ["created_at"]
    )

    # ---- 插入默认配置 ----
    op.execute(
        """
        INSERT INTO system_config (config_key, config_value, value_type, description, category) VALUES
        -- 文件类配置
        ('file.allowed_formats', '["pdf","docx","doc","md"]', 'json', '支持的文件格式列表', 'file'),
        ('file.max_size_mb', '50', 'int', '单个文件最大大小（MB）', 'file'),
        ('file.default_classification', '"unclassified"', 'string', '默认密级', 'file'),

        -- 分块策略配置（各格式独立）
        ('chunk.pdf.strategy', '"semantic"', 'string', 'PDF 分块策略', 'file'),
        ('chunk.pdf.chunk_size', '512', 'int', 'PDF 分块大小', 'file'),
        ('chunk.pdf.chunk_overlap', '50', 'int', 'PDF 分块重叠', 'file'),
        ('chunk.docx.strategy', '"semantic"', 'string', 'DOCX 分块策略', 'file'),
        ('chunk.docx.chunk_size', '512', 'int', 'DOCX 分块大小', 'file'),
        ('chunk.docx.chunk_overlap', '50', 'int', 'DOCX 分块重叠', 'file'),
        ('chunk.doc.strategy', '"fixed"', 'string', 'DOC 分块策略', 'file'),
        ('chunk.doc.chunk_size', '512', 'int', 'DOC 分块大小', 'file'),
        ('chunk.doc.chunk_overlap', '50', 'int', 'DOC 分块重叠', 'file'),
        ('chunk.md.strategy', '"sentence"', 'string', 'MD 分块策略', 'file'),
        ('chunk.md.chunk_size', '512', 'int', 'MD 分块大小', 'file'),
        ('chunk.md.chunk_overlap', '50', 'int', 'MD 分块重叠', 'file'),

        -- 检索配置
        ('retrieval.top_k', '20', 'int', '初始检索数量', 'retrieval'),
        ('retrieval.hybrid.enabled', 'true', 'bool', '是否启用混合检索', 'retrieval'),
        ('retrieval.hybrid.bm25_weight', '0.3', 'float', 'BM25 权重', 'retrieval'),
        ('retrieval.hybrid.vector_weight', '0.7', 'float', '向量检索权重', 'retrieval'),
        ('retrieval.mmr.enabled', 'true', 'bool', '是否启用 MMR 多样性排序', 'retrieval'),
        ('retrieval.mmr.lambda', '0.6', 'float', 'MMR λ 参数（越大越偏向相关性）', 'retrieval'),
        ('retrieval.mmr.top_n', '10', 'int', 'MMR 输出数量', 'retrieval'),
        ('retrieval.rerank.enabled', 'true', 'bool', '是否启用重排序', 'retrieval'),
        ('retrieval.rerank.top_n', '5', 'int', '重排序后保留数量', 'retrieval'),
        ('retrieval.quality_score.threshold', '0.5', 'float', '检索质量评分阈值', 'retrieval'),

        -- LLM 配置
        ('llm.model', '"deepseek-chat"', 'string', 'LLM 模型名称', 'llm'),
        ('llm.temperature', '0.1', 'float', 'LLM 温度参数', 'llm'),
        ('llm.max_tokens', '2048', 'int', 'LLM 最大生成 Token 数', 'llm')
        """
    )


def downgrade() -> None:
    """删除所有表"""
    op.drop_table("operation_logs")
    op.drop_table("sensitive_words")
    op.drop_table("blocked_words")
    op.drop_table("system_config")
    op.drop_table("files")
