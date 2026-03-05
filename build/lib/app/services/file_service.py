"""
文件服务
文件上传、下载、列表、删除、重解析的业务编排
"""
import uuid
from typing import Optional

import structlog

from app.config.constants import FileStatus
from app.core.storage.minio_storage import MinioStorage
from app.core.vector_store.milvus_store import MilvusStore
from app.models.file import File
from app.repositories.file_repo import FileRepository
from app.schemas.current_user import CurrentUser
from app.services.config_service import ConfigService

logger = structlog.get_logger(__name__)


class FileService:
    """文件管理服务"""

    def __init__(
        self,
        file_repo: FileRepository,
        storage: MinioStorage,
        vector_store: MilvusStore,
        config_service: ConfigService,
    ) -> None:
        self._repo = file_repo
        self._storage = storage
        self._vector = vector_store
        self._config = config_service

    async def upload_file(
        self,
        filename: str,
        data: bytes,
        file_format: str,
        classification: str,
        current_user: Optional[CurrentUser],
    ) -> File:
        """
        上传文件：写入 MinIO → 创建 DB 记录 → 返回文件对象（异步解析由 Worker 处理）
        :return: 创建的 File 对象（status=uploaded）
        """
        # 验证文件格式是否被允许
        allowed_formats = await self._config.get(
            "file.allowed_formats", ["pdf", "docx", "doc", "md"]
        )
        if file_format.lower() not in allowed_formats:
            raise ValueError(f"不支持的文件格式：{file_format}，支持格式：{allowed_formats}")

        # 验证文件大小
        max_size_mb = await self._config.get("file.max_size_mb", 50)
        max_size_bytes = int(max_size_mb) * 1024 * 1024
        if len(data) > max_size_bytes:
            raise ValueError(f"文件大小超过限制：{max_size_mb}MB")

        # 生成存储路径：files/{uuid}.{ext}
        file_id = str(uuid.uuid4())
        storage_key = f"files/{file_id}.{file_format.lower()}"

        # 上传到 MinIO
        storage_path = await self._storage.upload(
            object_path=storage_key,
            data=data,
            content_type=self._get_content_type(file_format),
        )
        logger.info("File uploaded to storage", file_id=file_id, path=storage_path)

        # 创建 DB 记录
        file = File(
            id=file_id,
            filename=filename,
            storage_path=storage_path,
            file_format=file_format.lower(),
            file_size=len(data),
            classification=classification,
            status=FileStatus.UPLOADED,
            uploaded_by=current_user.user_id if current_user else None,
        )
        file = await self._repo.create(file)
        logger.info("File record created", file_id=file_id)

        return file

    async def get_file(self, file_id: str) -> Optional[File]:
        """获取文件详情"""
        return await self._repo.get_by_id(file_id)

    async def list_files(
        self,
        page: int = 1,
        limit: int = 20,
        status: Optional[str] = None,
        classification: Optional[str] = None,
        file_format: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> tuple[list[File], int]:
        """分页获取文件列表"""
        return await self._repo.list_files(
            page=page,
            limit=limit,
            status=status,
            classification=classification,
            file_format=file_format,
            filename=filename,
        )

    async def get_download_url(self, file_id: str) -> Optional[str]:
        """获取文件下载预签名 URL"""
        file = await self._repo.get_by_id(file_id)
        if not file:
            return None
        return await self._storage.get_presigned_url(file.storage_path, expires=3600)

    async def delete_file(self, file_id: str) -> bool:
        """
        删除文件：MinIO → Milvus → DB
        :return: 是否成功
        """
        file = await self._repo.get_by_id(file_id)
        if not file:
            return False

        # 删除 MinIO 文件
        await self._storage.delete(file.storage_path)

        # 删除 Milvus 中的 chunks
        deleted_chunks = await self._vector.delete_by_file_id(file_id)
        logger.info("Milvus chunks deleted", file_id=file_id, count=deleted_chunks)

        # 删除 DB 记录
        await self._repo.delete(file_id)
        logger.info("File deleted", file_id=file_id)

        return True

    async def prepare_reparse(self, file_id: str) -> Optional[File]:
        """
        重解析前置处理：
        1. 验证状态为 parse_failed
        2. 清理 Milvus 中已有 chunks
        3. 重置状态为 uploaded
        :return: 更新后的 File 对象，状态不合法则返回 None
        """
        file = await self._repo.get_by_id(file_id)
        if not file:
            return None

        if file.status != FileStatus.PARSE_FAILED:
            logger.warning(
                "Reparse rejected: file not in parse_failed status",
                file_id=file_id,
                current_status=file.status,
            )
            return None

        # 清理旧的 Milvus 数据
        await self._vector.delete_by_file_id(file_id)

        # 重置状态
        await self._repo.update_status(file_id, FileStatus.UPLOADED)
        await self._repo.get_by_id(file_id)  # 刷新对象

        # 重新获取更新后的记录
        return await self._repo.get_by_id(file_id)

    @staticmethod
    def _get_content_type(file_format: str) -> str:
        """根据文件格式获取 MIME 类型"""
        mapping = {
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "doc": "application/msword",
            "md": "text/markdown",
        }
        return mapping.get(file_format.lower(), "application/octet-stream")
