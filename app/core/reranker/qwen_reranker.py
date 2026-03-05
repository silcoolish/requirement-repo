"""
Qwen Reranker 接口
调用 Qwen gte-rerank 模型对检索结果重新排序
"""
import structlog
from openai import AsyncOpenAI

from app.config.settings import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


class QwenReranker:
    """Qwen Reranker 客户端"""

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.qwen_api_key,
            base_url=settings.qwen_base_url,
        )
        self._model = settings.qwen_reranker_model

    async def rerank(
        self,
        query: str,
        documents: list[dict],
        top_n: int = 5,
    ) -> list[dict]:
        """
        对文档列表进行重排序
        :param query: 查询字符串
        :param documents: 待排序的文档列表（含 content 字段）
        :param top_n: 返回排序后的前 N 个
        :return: 重排序后的文档列表（追加 rerank_score 字段）
        """
        if not documents:
            return []

        passages = [doc.get("content", "") for doc in documents]

        try:
            # 调用 Qwen Reranker API（OpenAI-compatible 格式）
            response = await self._client.post(
                "/rerank",
                body={
                    "model": self._model,
                    "query": query,
                    "documents": passages,
                    "top_n": top_n,
                    "return_documents": False,
                },
                cast_to=object,
            )

            # 解析响应
            results = response.get("results", [])
            ranked = []
            for result in results:
                index = result["index"]
                rerank_score = result["relevance_score"]
                doc = dict(documents[index])
                doc["rerank_score"] = rerank_score
                ranked.append(doc)

            logger.info(
                "Reranking completed",
                input_count=len(documents),
                output_count=len(ranked),
            )
            return ranked

        except Exception as e:
            # 重排序失败时降级返回原顺序，取前 top_n 个
            logger.warning(
                "Reranking failed, falling back to original order",
                error=str(e),
            )
            return documents[:top_n]


# 模块级单例
_reranker: QwenReranker | None = None


def get_reranker() -> QwenReranker:
    """获取 Reranker 单例"""
    global _reranker
    if _reranker is None:
        _reranker = QwenReranker()
    return _reranker
