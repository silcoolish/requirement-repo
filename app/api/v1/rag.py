"""
RAG 问答 API 路由
提供非流式和 SSE 流式问答接口
"""
import structlog
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.session import get_db
from app.core.embedder.qwen_embedder import get_embedder
from app.core.reranker.qwen_reranker import get_reranker
from app.core.retriever.bm25_retriever import BM25Retriever
from app.core.storage.minio_storage import MinioStorage
from app.core.vector_store.milvus_store import MilvusStore
from app.dependencies import require_auth
from app.repositories.config_repo import ConfigRepository
from app.repositories.word_repo import WordRepository
from app.schemas.common import ApiResponse
from app.schemas.current_user import CurrentUser
from app.schemas.rag import RagQueryRequest, RagQueryResponse
from app.services.config_service import ConfigService
from app.services.rag_service import RagService
from app.services.word_service import WordService

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/rag", tags=["RAG 问答"])

# BM25 检索器（服务级单例，需要在应用启动时构建索引）
_bm25_retriever = BM25Retriever()


def _make_rag_service(session: AsyncSession) -> RagService:
    """创建 RAG 服务实例"""
    config_repo = ConfigRepository(session)
    word_repo = WordRepository(session)
    return RagService(
        config_service=ConfigService(config_repo),
        word_service=WordService(word_repo),
        vector_store=MilvusStore(),
        embedder=get_embedder(),
        reranker=get_reranker(),
        bm25_retriever=_bm25_retriever,
    )


@router.post(
    "/query",
    response_model=ApiResponse[RagQueryResponse],
    summary="非流式问答",
    description="基于 RAG 的需求文档智能问答，返回完整答案",
)
async def query(
    request: RagQueryRequest,
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """非流式 RAG 问答"""
    rag_service = _make_rag_service(session)
    response = await rag_service.query(
        question=request.question,
        current_user=current_user,
        session_id=request.session_id,
    )
    return ApiResponse.ok(response)


@router.post(
    "/query/stream",
    summary="流式问答（SSE）",
    description="基于 RAG 的流式问答，使用 Server-Sent Events 流式返回答案",
)
async def query_stream(
    request: RagQueryRequest,
    current_user: CurrentUser = Depends(require_auth),
    session: AsyncSession = Depends(get_db),
):
    """SSE 流式 RAG 问答"""
    rag_service = _make_rag_service(session)

    async def event_generator():
        async for chunk in rag_service.query_stream(
            question=request.question,
            current_user=current_user,
            session_id=request.session_id,
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
