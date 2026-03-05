"""
BM25 稀疏检索器
基于 rank-bm25 库实现 BM25 检索，使用 jieba 进行中文分词
注意：BM25 索引在内存中维护，适合中小规模文档集合
"""
from typing import Optional

import jieba
import structlog
from rank_bm25 import BM25Okapi

logger = structlog.get_logger(__name__)


class BM25Retriever:
    """BM25 稀疏检索器（内存索引）"""

    def __init__(self) -> None:
        self._corpus: list[dict] = []       # 原始文档列表
        self._tokenized: list[list[str]] = []  # 分词后的语料
        self._index: Optional[BM25Okapi] = None

    def build_index(self, documents: list[dict]) -> None:
        """
        构建 BM25 索引
        :param documents: 文档列表（含 content 和 chunk_id）
        """
        self._corpus = documents
        self._tokenized = [self._tokenize(doc["content"]) for doc in documents]
        if self._tokenized:
            self._index = BM25Okapi(self._tokenized)
        logger.info("BM25 index built", doc_count=len(documents))

    def retrieve(
        self,
        query: str,
        top_k: int,
        classifications: Optional[list[str]] = None,
    ) -> list[dict]:
        """
        执行 BM25 检索
        :param query: 查询字符串
        :param top_k: 返回数量
        :param classifications: 密级过滤（可选）
        :return: 检索结果列表（含 bm25_score 字段）
        """
        if not self._index or not self._corpus:
            return []

        query_tokens = self._tokenize(query)
        scores = self._index.get_scores(query_tokens)

        # 将分数与文档配对并排序
        scored_docs = []
        for idx, score in enumerate(scores):
            doc = self._corpus[idx]
            # 密级过滤
            if classifications and doc.get("classification") not in classifications:
                continue
            scored_docs.append({**doc, "bm25_score": float(score)})

        # 按分数降序排序并返回 top_k
        scored_docs.sort(key=lambda x: x["bm25_score"], reverse=True)
        results = scored_docs[:top_k]

        logger.info("BM25 retrieval completed", result_count=len(results))
        return results

    def _tokenize(self, text: str) -> list[str]:
        """中文分词（jieba 精确模式）"""
        return list(jieba.cut(text))
