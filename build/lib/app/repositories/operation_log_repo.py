"""
操作日志仓库层
"""
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.operation_log import OperationLog


class OperationLogRepository:
    """操作日志仓库"""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        user_id: Optional[str],
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        request_data: Optional[str] = None,
        response_status: Optional[int] = None,
        ip: Optional[str] = None,
    ) -> OperationLog:
        """创建操作日志记录"""
        log = OperationLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            request_data=request_data,
            response_status=response_status,
            ip=ip,
        )
        self._session.add(log)
        await self._session.flush()
        return log

    async def list_logs(
        self,
        page: int = 1,
        limit: int = 20,
        user_id: Optional[str] = None,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
    ) -> tuple[list[OperationLog], int]:
        """分页查询操作日志"""
        query = select(OperationLog)
        count_query = select(func.count(OperationLog.id))

        if user_id:
            query = query.where(OperationLog.user_id == user_id)
            count_query = count_query.where(OperationLog.user_id == user_id)
        if action:
            query = query.where(OperationLog.action == action)
            count_query = count_query.where(OperationLog.action == action)
        if resource_type:
            query = query.where(OperationLog.resource_type == resource_type)
            count_query = count_query.where(OperationLog.resource_type == resource_type)

        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        query = (
            query.order_by(OperationLog.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        result = await self._session.execute(query)
        return list(result.scalars().all()), total
