"""
向量数据库抽象基类
定义向量存储操作的统一接口
"""
from abc import ABC, abstractmethod
from typing import Optional


class VectorStore(ABC):
    """向量数据库抽象接口"""

    @abstractmethod
    async def add_nodes(self, nodes: list[dict]) -> int:
        """
        批量插入向量节点
        :param nodes: 节点列表，每个节点包含 chunk_id, file_id, content,
                      classification, chunk_index, metadata, embedding
        :return: 插入数量
        """

    @abstractmethod
    async def search(
        self,
        query_embedding: list[float],
        top_k: int,
        classifications: list[str],
        file_ids: Optional[list[str]] = None,
    ) -> list[dict]:
        """
        向量相似度检索
        :param query_embedding: 查询向量
        :param top_k: 返回数量
        :param classifications: 允许的密级列表（权限过滤）
        :param file_ids: 可选的文件 ID 过滤
        :return: 检索结果列表
        """

    @abstractmethod
    async def delete_by_file_id(self, file_id: str) -> int:
        """
        按文件 ID 删除所有 chunks
        :return: 删除数量
        """

    @abstractmethod
    async def ensure_collection(self) -> None:
        """确保 Collection 存在（不存在则创建）"""
