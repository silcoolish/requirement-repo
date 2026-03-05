"""
存储后端抽象基类
定义文件存储操作的统一接口
"""
from abc import ABC, abstractmethod


class StorageBackend(ABC):
    """文件存储后端抽象接口"""

    @abstractmethod
    async def upload(
        self, object_path: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> str:
        """
        上传文件
        :param object_path: 对象路径（bucket/key 格式）
        :param data: 文件字节内容
        :param content_type: MIME 类型
        :return: 存储路径
        """

    @abstractmethod
    async def download(self, object_path: str) -> bytes:
        """
        下载文件
        :param object_path: 对象路径
        :return: 文件字节内容
        """

    @abstractmethod
    async def delete(self, object_path: str) -> None:
        """
        删除文件
        :param object_path: 对象路径
        """

    @abstractmethod
    async def get_presigned_url(self, object_path: str, expires: int = 3600) -> str:
        """
        获取预签名下载 URL
        :param object_path: 对象路径
        :param expires: 有效期（秒）
        :return: 预签名 URL
        """

    @abstractmethod
    async def ensure_bucket(self) -> None:
        """确保存储桶存在（若不存在则创建）"""
