"""
MinIO 文件存储实现
使用 minio 官方 Python SDK 实现文件上传、下载、删除和预签名 URL
"""
import io
from datetime import timedelta

import structlog
from minio import Minio
from minio.error import S3Error

from app.config.settings import get_settings
from app.core.storage.base import StorageBackend

logger = structlog.get_logger(__name__)
settings = get_settings()


class MinioStorage(StorageBackend):
    """MinIO 对象存储实现"""

    def __init__(self) -> None:
        self._client = Minio(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        self._bucket = settings.minio_bucket

    async def ensure_bucket(self) -> None:
        """确保存储桶存在，不存在则创建"""
        # minio SDK 是同步 API，在异步环境中直接调用（IO 操作轻量）
        found = self._client.bucket_exists(self._bucket)
        if not found:
            self._client.make_bucket(self._bucket)
            logger.info("MinIO bucket created", bucket=self._bucket)
        else:
            logger.debug("MinIO bucket already exists", bucket=self._bucket)

    async def upload(
        self,
        object_path: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """上传文件到 MinIO"""
        # object_path 格式：bucket/key，此处 key 为路径去掉 bucket 前缀
        key = self._extract_key(object_path)
        self._client.put_object(
            bucket_name=self._bucket,
            object_name=key,
            data=io.BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        logger.info("File uploaded to MinIO", key=key, size=len(data))
        return f"{self._bucket}/{key}"

    async def download(self, object_path: str) -> bytes:
        """从 MinIO 下载文件"""
        key = self._extract_key(object_path)
        try:
            response = self._client.get_object(
                bucket_name=self._bucket,
                object_name=key,
            )
            return response.read()
        finally:
            response.close()
            response.release_conn()

    async def delete(self, object_path: str) -> None:
        """从 MinIO 删除文件"""
        key = self._extract_key(object_path)
        try:
            self._client.remove_object(
                bucket_name=self._bucket,
                object_name=key,
            )
            logger.info("File deleted from MinIO", key=key)
        except S3Error as e:
            logger.warning("Failed to delete file from MinIO", key=key, error=str(e))

    async def get_presigned_url(self, object_path: str, expires: int = 3600) -> str:
        """获取预签名下载 URL"""
        key = self._extract_key(object_path)
        url = self._client.presigned_get_object(
            bucket_name=self._bucket,
            object_name=key,
            expires=timedelta(seconds=expires),
        )
        return url

    def _extract_key(self, object_path: str) -> str:
        """从 'bucket/key' 格式中提取 key"""
        prefix = f"{self._bucket}/"
        if object_path.startswith(prefix):
            return object_path[len(prefix):]
        return object_path
