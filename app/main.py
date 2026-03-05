"""
FastAPI 应用入口
注册路由、中间件、生命周期事件
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware.auth import AuthMiddleware
from app.api.middleware.error_handler import register_exception_handlers
from app.api.middleware.logging import LoggingMiddleware
from app.api.router import api_router
from app.config.settings import get_settings
from app.core.parsers.registry import setup_parsers
from app.core.chunkers.registry import setup_chunkers
from app.core.storage.minio_storage import MinioStorage
from app.core.vector_store.milvus_store import MilvusStore
from app.utils.logging import configure_logging
from app.worker.startup import start_workers

settings = get_settings()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    应用生命周期管理
    启动时：初始化存储、向量库、注册解析器/分块器、启动 Worker
    关闭时：取消 Worker 协程
    """
    # 配置日志
    configure_logging(settings.log_level)
    logger.info("Application starting", env=settings.app_env)

    # 注册文档解析器和分块器
    setup_parsers()
    setup_chunkers()
    logger.info("Parsers and chunkers registered")

    # 确保 MinIO bucket 存在
    storage = MinioStorage()
    await storage.ensure_bucket()
    logger.info("MinIO bucket ready")

    # 确保 Milvus collection 存在
    vector_store = MilvusStore()
    await vector_store.ensure_collection()
    logger.info("Milvus collection ready")

    # 启动异步 Worker 协程
    worker_tasks = start_workers()
    logger.info("Application started")

    yield

    # 关闭时取消所有 Worker
    for task in worker_tasks:
        task.cancel()
    logger.info("Application shutting down")


# 创建 FastAPI 应用实例
app = FastAPI(
    title="需求文档知识库系统",
    description="基于 RAG 的需求文档智能检索问答系统",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# 注册中间件（注意顺序：后注册先执行）
app.add_middleware(LoggingMiddleware)
app.add_middleware(AuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册全局异常处理器
register_exception_handlers(app)

# 注册路由
app.include_router(api_router)


@app.get("/", tags=["健康检查"])
async def root():
    """根路径健康检查"""
    return {"status": "ok", "service": "requirement-repo"}


@app.get("/health", tags=["健康检查"])
async def health():
    """健康检查接口"""
    return {"status": "healthy", "version": "0.1.0"}
