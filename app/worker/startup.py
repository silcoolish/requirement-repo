"""
Worker 启动模块
在 FastAPI lifespan 中启动异步 Worker 协程
使用 asyncio.Semaphore 控制并发数量
"""
import asyncio

import structlog

from app.config.settings import get_settings
from app.core.embedder.qwen_embedder import QwenEmbedder
from app.core.storage.minio_storage import MinioStorage
from app.core.vector_store.milvus_store import MilvusStore
from app.worker.pipeline import DocumentPipeline
from app.worker.task_queue import ParseTask, get_task_queue

logger = structlog.get_logger(__name__)
settings = get_settings()


async def worker_loop(
    pipeline: DocumentPipeline,
    semaphore: asyncio.Semaphore,
    worker_id: int,
) -> None:
    """
    单个 Worker 协程主循环
    持续从任务队列获取任务并处理
    """
    queue = get_task_queue()
    logger.info("Worker started", worker_id=worker_id)

    while True:
        try:
            task: ParseTask = await queue.get()
            logger.info("Worker got task", worker_id=worker_id, file_id=task.file_id)

            async with semaphore:
                try:
                    await pipeline.process(task)
                except Exception as e:
                    logger.error(
                        "Worker task failed",
                        worker_id=worker_id,
                        file_id=task.file_id,
                        error=str(e),
                    )
                finally:
                    queue.task_done()

        except asyncio.CancelledError:
            logger.info("Worker cancelled", worker_id=worker_id)
            break
        except Exception as e:
            logger.error("Worker loop error", worker_id=worker_id, error=str(e))
            # 短暂等待后继续，防止崩溃循环
            await asyncio.sleep(1)


def start_workers() -> list[asyncio.Task]:
    """
    启动 N 个 Worker 协程
    由 FastAPI lifespan 调用
    :return: Worker Task 列表（用于 shutdown 时取消）
    """
    storage = MinioStorage()
    vector_store = MilvusStore()
    embedder = QwenEmbedder()
    pipeline = DocumentPipeline(storage, vector_store, embedder)

    # 并发信号量（同一时刻最多处理 N 个任务）
    semaphore = asyncio.Semaphore(settings.worker_concurrency)

    tasks = []
    for i in range(settings.worker_concurrency):
        task = asyncio.create_task(
            worker_loop(pipeline, semaphore, worker_id=i + 1),
            name=f"document-worker-{i + 1}",
        )
        tasks.append(task)

    logger.info(
        "Document workers started",
        count=settings.worker_concurrency,
    )
    return tasks
