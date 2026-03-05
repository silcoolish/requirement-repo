"""
Qwen Embedding 接口
调用 Qwen text-embedding-v3 模型生成文本向量
使用 OpenAI-compatible API 格式
"""
import structlog
from openai import AsyncOpenAI

from app.config.settings import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


class QwenEmbedder:
    """Qwen Embedding 客户端（OpenAI-compatible API）"""

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.qwen_api_key,
            base_url=settings.qwen_base_url,
        )
        self._model = settings.qwen_embedding_model

    async def embed(self, text: str) -> list[float]:
        """
        生成单条文本的 embedding 向量
        :param text: 输入文本
        :return: 向量列表（1536 维）
        """
        text = text.strip().replace("\n", " ")
        response = await self._client.embeddings.create(
            model=self._model,
            input=text,
            encoding_format="float",
        )
        return response.data[0].embedding

    async def embed_batch(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        """
        批量生成 embedding 向量
        :param texts: 文本列表
        :param batch_size: 每批处理数量（避免超出 API 限制）
        :return: 向量列表
        """
        all_embeddings = []
        clean_texts = [t.strip().replace("\n", " ") for t in texts]

        for i in range(0, len(clean_texts), batch_size):
            batch = clean_texts[i: i + batch_size]
            response = await self._client.embeddings.create(
                model=self._model,
                input=batch,
                encoding_format="float",
            )
            # API 返回的顺序与输入顺序一致
            batch_embeddings = [item.embedding for item in sorted(response.data, key=lambda x: x.index)]
            all_embeddings.extend(batch_embeddings)
            logger.debug(
                "Embedding batch processed",
                batch_start=i,
                batch_size=len(batch),
            )

        return all_embeddings


# 模块级单例
_embedder: QwenEmbedder | None = None


def get_embedder() -> QwenEmbedder:
    """获取 Embedder 单例"""
    global _embedder
    if _embedder is None:
        _embedder = QwenEmbedder()
    return _embedder
