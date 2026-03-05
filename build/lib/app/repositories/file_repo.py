"""
文件仓库层
封装所有文件相关的数据库操作
"""
from typing import Optional

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.file import File


class FileRepository:
    """文件记录仓库"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, file: File) -> File:
        """创建文件记录"""
        self._session.add(file)
        await self._session.flush()
        await self._session.refresh(file)
        return file

    async def get_by_id(self, file_id: str) -> Optional[File]:
        """按 ID 查询文件"""
        result = await self._session.execute(
            select(File).where(File.id == file_id)
        )
        return result.scalar_one_or_none()

    async def list_files(
        self,
        page: int = 1,
        limit: int = 20,
        status: Optional[str] = None,
        classification: Optional[str] = None,
        file_format: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> tuple[list[File], int]:
        """分页查询文件列表，返回 (records, total)"""
        query = select(File)
        count_query = select(func.count(File.id))

        # 动态过滤条件
        if status:
            query = query.where(File.status == status)
            count_query = count_query.where(File.status == status)
        if classification:
            query = query.where(File.classification == classification)
            count_query = count_query.where(File.classification == classification)
        if file_format:
            query = query.where(File.file_format == file_format)
            count_query = count_query.where(File.file_format == file_format)
        if filename:
            query = query.where(File.filename.like(f"%{filename}%"))
            count_query = count_query.where(File.filename.like(f"%{filename}%"))

        # 查询总数
        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        # 分页查询
        query = (
            query.order_by(File.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        result = await self._session.execute(query)
        return list(result.scalars().all()), total

    async def update_status(
        self,
        file_id: str,
        status: str,
        error_message: Optional[str] = None,
        chunk_count: Optional[int] = None,
    ) -> None:
        """更新文件处理状态"""
        values: dict = {"status": status}
        if error_message is not None:
            values["error_message"] = error_message
        if chunk_count is not None:
            values["chunk_count"] = chunk_count
        # 解析成功时清除错误信息
        if status == "parsed":
            values["error_message"] = None

        await self._session.execute(
            update(File).where(File.id == file_id).values(**values)
        )

    async def delete(self, file_id: str) -> bool:
        """删除文件记录，返回是否成功"""
        file = await self.get_by_id(file_id)
        if not file:
            return False
        await self._session.delete(file)
        return True
