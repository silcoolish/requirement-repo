"""
应用配置模块
从 .env 文件和环境变量读取配置，使用 Pydantic BaseSettings 进行类型验证
"""
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置类，通过 Pydantic BaseSettings 自动从环境变量加载"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- 数据库 ----
    database_url: str = (
        "mysql+aiomysql://root:123456@localhost:3306/requirement_repo?charset=utf8mb4"
    )

    # ---- MinIO 对象存储 ----
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "requirement-repo"
    minio_secure: bool = False

    # ---- Milvus 向量数据库 ----
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_db_name: str = "requirement_repo"
    milvus_collection: str = "document_chunks"

    # ---- JWT 认证（外部用户管理服务签发的 Token）----
    auth_jwt_secret: str = "dev-secret-key"
    auth_jwt_public_key: Optional[str] = None
    auth_jwt_algorithm: str = "HS256"
    auth_jwt_issuer: Optional[str] = None

    # ---- 外部用户服务（预留）----
    user_service_url: str = "http://user-service:8080"

    # ---- Deepseek LLM ----
    deepseek_api_key: str = "your-deepseek-api-key"
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # ---- Qwen Embedding & Reranker ----
    qwen_api_key: str = "your-qwen-api-key"
    qwen_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_embedding_model: str = "text-embedding-v3"
    qwen_reranker_model: str = "gte-rerank"

    # ---- 应用 ----
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_debug: bool = True
    log_level: str = "INFO"

    # ---- 异步 Worker ----
    worker_concurrency: int = 3
    task_queue_max_size: int = 100

    @property
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """获取应用配置单例（带缓存）"""
    return Settings()
