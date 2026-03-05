"""
分块策略抽象基类
"""
from abc import ABC, abstractmethod

from llama_index.core import Document
from llama_index.core.schema import TextNode


class Chunker(ABC):
    """文档分块器抽象接口"""

    @abstractmethod
    async def chunk(
        self,
        documents: list[Document],
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ) -> list[TextNode]:
        """
        将文档列表分块为 TextNode 列表
        :param documents: LlamaIndex Document 列表
        :param chunk_size: 每块的目标大小（字符数）
        :param chunk_overlap: 相邻块的重叠大小
        :return: TextNode 列表
        """

    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """返回策略名称"""
