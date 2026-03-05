"""
混合检索器
结合向量检索和 BM25 检索，使用 RRF（倒数排名融合）算法合并结果
"""
import structlog

from app.core.retriever.bm25_retriever import BM25Retriever
from app.core.retriever.vector_retriever import VectorRetriever

logger = structlog.get_logger(__name__)


class HybridRetriever:
    """
    混合检索器：向量检索 + BM25 检索 + RRF 融合
    RRF（Reciprocal Rank Fusion）算法：
        rrf_score(d) = sum(1 / (k + rank_i(d)) for each ranker i)
        k 通常取 60（防止最高排名文档权重过大）
    """

    RRF_K = 60

    def __init__(
        self,
        vector_retriever: VectorRetriever,
        bm25_retriever: BM25Retriever,
        vector_weight: float = 0.7,
        bm25_weight: float = 0.3,
    ) -> None:
        self._vector = vector_retriever
        self._bm25 = bm25_retriever
        self._vector_weight = vector_weight
        self._bm25_weight = bm25_weight

    async def retrieve(
        self,
        query: str,
        query_embedding: list[float],
        top_k: int,
        classifications: list[str],
        hybrid_enabled: bool = True,
    ) -> list[dict]:
        """
        执行混合检索
        :param query: 原始查询字符串（BM25 使用）
        :param query_embedding: 查询向量（向量检索使用）
        :param top_k: 最终返回数量
        :param classifications: 密级过滤
        :param hybrid_enabled: 是否启用混合检索（False 时只用向量检索）
        :return: 融合后的检索结果
        """
        # 向量检索
        vector_results = await self._vector.retrieve(
            query_embedding=query_embedding,
            top_k=top_k * 2,  # 多取一些供 RRF 融合
            classifications=classifications,
        )

        if not hybrid_enabled:
            return vector_results[:top_k]

        # BM25 检索
        bm25_results = self._bm25.retrieve(
            query=query,
            top_k=top_k * 2,
            classifications=classifications,
        )

        # RRF 融合
        fused = self._rrf_fuse(vector_results, bm25_results, top_k)
        logger.info(
            "Hybrid retrieval completed",
            vector_count=len(vector_results),
            bm25_count=len(bm25_results),
            fused_count=len(fused),
        )
        return fused

    def _rrf_fuse(
        self,
        vector_results: list[dict],
        bm25_results: list[dict],
        top_k: int,
    ) -> list[dict]:
        """
        RRF 算法融合两个排序列表
        使用 chunk_id 作为文档唯一标识符
        """
        scores: dict[str, float] = {}
        doc_map: dict[str, dict] = {}

        # 向量检索结果贡献（加权）
        for rank, doc in enumerate(vector_results, start=1):
            chunk_id = doc.get("chunk_id", "")
            rrf = self._vector_weight / (self.RRF_K + rank)
            scores[chunk_id] = scores.get(chunk_id, 0) + rrf
            doc_map[chunk_id] = doc

        # BM25 检索结果贡献（加权）
        for rank, doc in enumerate(bm25_results, start=1):
            chunk_id = doc.get("chunk_id", "")
            rrf = self._bm25_weight / (self.RRF_K + rank)
            scores[chunk_id] = scores.get(chunk_id, 0) + rrf
            if chunk_id not in doc_map:
                doc_map[chunk_id] = doc

        # 按融合分数降序排序
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

        results = []
        for chunk_id in sorted_ids[:top_k]:
            doc = dict(doc_map[chunk_id])
            doc["score"] = scores[chunk_id]
            results.append(doc)

        return results
