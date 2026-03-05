"""
API 路由汇总
注册所有子路由
"""
from fastapi import APIRouter

from app.api.v1 import files, rag
from app.api.v1.admin import config, words

api_router = APIRouter(prefix="/api/v1")

# 文件管理
api_router.include_router(files.router)

# RAG 问答
api_router.include_router(rag.router)

# 后台管理
api_router.include_router(config.router, prefix="/admin")
api_router.include_router(words.router, prefix="/admin")
