"""
分块策略注册表
"""
from typing import Optional

from app.core.chunkers.base import Chunker


class ChunkerRegistry:
    """分块策略注册表（扩展点：新策略只需 register 即可）"""

    _registry: dict[str, Chunker] = {}

    @classmethod
    def register(cls, strategy: str, chunker: Chunker) -> None:
        """注册分块策略"""
        cls._registry[strategy.lower()] = chunker

    @classmethod
    def get(cls, strategy: str) -> Optional[Chunker]:
        """按策略名称获取分块器"""
        return cls._registry.get(strategy.lower())

    @classmethod
    def supported_strategies(cls) -> list[str]:
        """返回所有已注册的分块策略"""
        return list(cls._registry.keys())


def setup_chunkers() -> None:
    """初始化并注册所有内置分块策略"""
    from app.core.chunkers.sentence_chunker import SentenceChunker
    from app.core.chunkers.semantic_chunker import SemanticChunker
    from app.core.chunkers.fixed_size_chunker import FixedSizeChunker

    ChunkerRegistry.register("sentence", SentenceChunker())
    ChunkerRegistry.register("semantic", SemanticChunker())
    ChunkerRegistry.register("fixed", FixedSizeChunker())
