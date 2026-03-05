"""
文档处理流水线
执行完整的文档解析、分块、Embedding、入库流程
"""
import uuid

import structlog

from app.config.constants import FileStatus
from app.core.chunkers.registry import ChunkerRegistry
from app.core.database.session import get_db_session
from app.core.embedder.qwen_embedder import QwenEmbedder
from app.core.parsers.registry import ParserRegistry
from app.core.storage.minio_storage import MinioStorage
from app.core.vector_store.milvus_store import MilvusStore
from app.repositories.file_repo import FileRepository
from app.services.config_service import ConfigService
from app.worker.task_queue import ParseTask

logger = structlog.get_logger(__name__)


class DocumentPipeline:
    """
    文档处理流水线
    步骤：下载 → 解析 → 分块 → Embedding → 入库 Milvus → 更新状态
    """

    def __init__(
        self,
        storage: MinioStorage,
        vector_store: MilvusStore,
        embedder: QwenEmbedder,
    ) -> None:
        self._storage = storage
        self._vector_store = vector_store
        self._embedder = embedder

    async def process(self, task: ParseTask) -> None:
        """
        处理单个文档解析任务
        :param task: 解析任务
        """
        file_id = task.file_id
        logger.info("Pipeline started", file_id=file_id, filename=task.filename)

        async with get_db_session() as session:
            file_repo = FileRepository(session)
            config_service = ConfigService(
                __import__("app.repositories.config_repo", fromlist=["ConfigRepository"]).ConfigRepository(session)
            )

            try:
                # 1. 更新状态为 parsing
                await file_repo.update_status(file_id, FileStatus.PARSING)

                # 2. 从 MinIO 下载文件字节流
                data = await self._storage.download(task.storage_path)
                logger.info("File downloaded", file_id=file_id, size=len(data))

                # 3. 使用对应格式的解析器解析文件
                parser = ParserRegistry.get(task.file_format)
                if not parser:
                    raise ValueError(f"No parser found for format: {task.file_format}")

                documents = await parser.parse(data, task.filename)
                if not documents:
                    raise ValueError("Parser returned no documents")

                # 4. 读取分块配置
                strategy = await config_service.get(
                    f"chunk.{task.file_format}.strategy", "sentence"
                )
                chunk_size = int(await config_service.get(
                    f"chunk.{task.file_format}.chunk_size", 512
                ))
                chunk_overlap = int(await config_service.get(
                    f"chunk.{task.file_format}.chunk_overlap", 50
                ))

                # 5. 分块
                chunker = ChunkerRegistry.get(strategy)
                if not chunker:
                    # 降级使用句子分块
                    chunker = ChunkerRegistry.get("sentence")

                nodes = await chunker.chunk(
                    documents=documents,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                )
                if not nodes:
                    raise ValueError("Chunker returned no nodes")

                logger.info(
                    "Document chunked",
                    file_id=file_id,
                    chunk_count=len(nodes),
                )

                # 6. 批量生成 Embedding
                texts = [node.text for node in nodes]
                embeddings = await self._embedder.embed_batch(texts)

                # 7. 注入 file_id、classification 到节点元数据，构建向量节点
                vector_nodes = []
                for idx, (node, embedding) in enumerate(zip(nodes, embeddings)):
                    metadata = {
                        **node.metadata,
                        "filename": task.filename,
                    }
                    vector_nodes.append({
                        "chunk_id": str(uuid.uuid4()),
                        "file_id": file_id,
                        "content": node.text,
                        "classification": task.classification,
                        "chunk_index": idx,
                        "metadata": metadata,
                        "embedding": embedding,
                    })

                # 8. 批量写入 Milvus
                inserted = await self._vector_store.add_nodes(vector_nodes)

                # 9. 更新 DB 状态为 parsed
                await file_repo.update_status(
                    file_id,
                    FileStatus.PARSED,
                    chunk_count=inserted,
                )
                logger.info(
                    "Pipeline completed successfully",
                    file_id=file_id,
                    chunk_count=inserted,
                )

            except Exception as e:
                error_msg = str(e)
                logger.error(
                    "Pipeline failed",
                    file_id=file_id,
                    error=error_msg,
                )
                # 更新状态为 parse_failed
                await file_repo.update_status(
                    file_id,
                    FileStatus.PARSE_FAILED,
                    error_message=error_msg,
                )
