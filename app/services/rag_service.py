"""
RAG 问答服务
编排 LangGraph RAG 流程，处理非流式和流式问答
"""
import uuid
from typing import AsyncGenerator, Optional

import structlog

from app.config.constants import PERMISSION_ACCESSIBLE_CLASSIFICATIONS
from app.core.embedder.qwen_embedder import QwenEmbedder
from app.core.graph.rag_graph import build_rag_graph
from app.core.graph.state import RagState
from app.core.retriever.bm25_retriever import BM25Retriever
from app.core.retriever.hybrid_retriever import HybridRetriever
from app.core.retriever.vector_retriever import VectorRetriever
from app.core.reranker.qwen_reranker import QwenReranker
from app.core.vector_store.milvus_store import MilvusStore
from app.schemas.current_user import CurrentUser
from app.schemas.rag import RagQueryResponse, SourceDocument
from app.services.config_service import ConfigService
from app.services.word_service import WordService

logger = structlog.get_logger(__name__)


class RagService:
    """RAG 问答服务"""

    def __init__(
        self,
        config_service: ConfigService,
        word_service: WordService,
        vector_store: MilvusStore,
        embedder: QwenEmbedder,
        reranker: QwenReranker,
        bm25_retriever: BM25Retriever,
    ) -> None:
        self._config = config_service
        self._words = word_service
        self._vector_store = vector_store
        self._embedder = embedder
        self._reranker = reranker
        self._bm25 = bm25_retriever

    async def query(
        self,
        question: str,
        current_user: CurrentUser,
        session_id: Optional[str] = None,
    ) -> RagQueryResponse:
        """
        非流式 RAG 问答
        :param question: 用户问题
        :param current_user: 当前用户（含权限信息）
        :param session_id: 会话 ID（可选）
        :return: 问答响应
        """
        if not session_id:
            session_id = str(uuid.uuid4())

        # 获取用户可访问的密级列表
        accessible_classifications = PERMISSION_ACCESSIBLE_CLASSIFICATIONS.get(
            current_user.permission, ["unclassified"]
        )

        # 生成查询向量
        query_embedding = await self._embedder.embed(question)

        # 加载系统配置
        config = await self._config.get_all_as_dict()

        # 加载词库
        sensitive_words = await self._words.get_active_sensitive_words()
        blocked_words = await self._words.get_active_blocked_words()

        # 构建检索器
        vector_retriever = VectorRetriever(self._vector_store)
        bm25_weight = float(config.get("retrieval.hybrid.bm25_weight", 0.3))
        vector_weight = float(config.get("retrieval.hybrid.vector_weight", 0.7))
        hybrid_retriever = HybridRetriever(
            vector_retriever=vector_retriever,
            bm25_retriever=self._bm25,
            vector_weight=vector_weight,
            bm25_weight=bm25_weight,
        )

        # 构建初始状态
        initial_state: RagState = {
            "question": question,
            "session_id": session_id,
            "query_embedding": query_embedding,
            "user_permission": current_user.permission,
            "accessible_classifications": accessible_classifications,
            "retrieved_nodes": [],
            "mmr_nodes": [],
            "reranked_nodes": [],
            "quality_score": 0.0,
            "answer": "",
            "sources": [],
            "sensitive_hit": False,
            "sensitive_hint": None,
            "no_result": False,
        }

        # 构建并执行 RAG 图
        graph = build_rag_graph(
            retriever=hybrid_retriever,
            reranker=self._reranker,
            config=config,
            sensitive_words=sensitive_words,
            blocked_words=blocked_words,
            query_embedding=query_embedding,
        )

        final_state = await graph.ainvoke(initial_state)

        # 构建响应
        sources = [
            SourceDocument(
                file_id=s.get("file_id", ""),
                filename=s.get("filename", ""),
                chunk_index=s.get("chunk_index", 0),
                content_snippet=s.get("content_snippet", ""),
                classification=s.get("classification", ""),
                score=float(s.get("score", 0.0)),
            )
            for s in final_state.get("sources", [])
        ]

        return RagQueryResponse(
            answer=final_state.get("answer", ""),
            sources=sources,
            quality_score=final_state.get("quality_score", 0.0),
            no_result=final_state.get("no_result", False),
            sensitive_hit=final_state.get("sensitive_hit", False),
            sensitive_hint=final_state.get("sensitive_hint"),
            session_id=session_id,
        )

    async def query_stream(
        self,
        question: str,
        current_user: CurrentUser,
        session_id: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """
        流式 RAG 问答（SSE 格式）
        先执行检索和处理，再流式输出 LLM 生成的答案
        """
        if not session_id:
            session_id = str(uuid.uuid4())

        # 非流式部分（检索、MMR、重排序）与普通查询相同
        response = await self.query(question, current_user, session_id)

        # 将答案按字符流式输出（简化实现，生产环境可对接 LLM 流式 API）
        yield f"data: {{'session_id': '{session_id}', 'type': 'start'}}\n\n"

        if response.sensitive_hit:
            yield f"data: {{'type': 'answer', 'content': '{response.answer}'}}\n\n"
        elif response.no_result:
            yield f"data: {{'type': 'no_result', 'content': '{response.answer}'}}\n\n"
        else:
            # 模拟流式输出答案（每次输出若干字符）
            chunk_size = 10
            answer = response.answer
            for i in range(0, len(answer), chunk_size):
                chunk = answer[i: i + chunk_size]
                yield f"data: {{'type': 'answer', 'content': '{chunk}'}}\n\n"

        yield f"data: {{'type': 'done', 'quality_score': {response.quality_score}}}\n\n"
