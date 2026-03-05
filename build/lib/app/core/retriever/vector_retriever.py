"""
纯向量检索器
基于 Milvus 向量相似度检索
"""
import structlog

from app.core.vector_store.milvus_store import MilvusStore

logger = structlog.get_logger(__name__)


class VectorRetriever:
    """向量检索器"""

    def __init__(self, vector_store: MilvusStore) -> None:
        self._store = vector_store

    async def retrieve(
        self,
        query_embedding: list[float],
        top_k: int,
        classifications: list[str],
    ) -> list[dict]:
        """
        执行向量检索
        :param query_embedding: 查询向量
        :param top_k: 返回数量
        :param classifications: 允许的密级列表
        :return: 检索结果列表
        """
        results = await self._store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            classifications=classifications,
        )
        logger.info("Vector retrieval completed", result_count=len(results))
        return results
