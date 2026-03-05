"""
异步任务队列
使用 asyncio.Queue 实现文档处理任务队列
"""
import asyncio
from dataclasses import dataclass


@dataclass
class ParseTask:
    """文档解析任务"""
    file_id: str
    storage_path: str
    file_format: str
    classification: str
    filename: str


class TaskQueue:
    """asyncio 任务队列单例"""

    def __init__(self, max_size: int = 100) -> None:
        self._queue: asyncio.Queue[ParseTask] = asyncio.Queue(maxsize=max_size)

    async def put(self, task: ParseTask) -> None:
        """将任务加入队列（非阻塞，满时抛出 QueueFull）"""
        self._queue.put_nowait(task)

    async def get(self) -> ParseTask:
        """从队列获取任务（阻塞等待）"""
        return await self._queue.get()

    def task_done(self) -> None:
        """标记任务完成"""
        self._queue.task_done()

    def qsize(self) -> int:
        """返回当前队列长度"""
        return self._queue.qsize()

    def is_empty(self) -> bool:
        """检查队列是否为空"""
        return self._queue.empty()


# 全局任务队列单例
_task_queue: TaskQueue | None = None


def get_task_queue() -> TaskQueue:
    """获取全局任务队列单例"""
    global _task_queue
    if _task_queue is None:
        from app.config.settings import get_settings
        settings = get_settings()
        _task_queue = TaskQueue(max_size=settings.task_queue_max_size)
    return _task_queue
