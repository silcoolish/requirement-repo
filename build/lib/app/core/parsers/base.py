"""
文档解析器抽象基类
所有文档解析器实现该接口
"""
from abc import ABC, abstractmethod

from llama_index.core import Document


class DocumentParser(ABC):
    """文档解析器抽象接口"""

    @abstractmethod
    async def parse(self, data: bytes, filename: str) -> list[Document]:
        """
        解析文件内容为 LlamaIndex Document 列表
        :param data: 文件字节内容
        :param filename: 原始文件名（用于元数据）
        :return: Document 列表
        """

    @property
    @abstractmethod
    def supported_format(self) -> str:
        """返回该解析器支持的文件格式"""
