"""
Milvus 向量数据库实现
支持 HNSW 索引和密级字段过滤（权限控制）
"""
import json
from typing import Optional

import structlog
from pymilvus import (
    Collection,
    CollectionSchema,
    DataType,
    FieldSchema,
    MilvusClient,
    connections,
    utility,
)

from app.config.settings import get_settings
from app.core.vector_store.base import VectorStore

logger = structlog.get_logger(__name__)
settings = get_settings()

# Milvus Collection 字段名常量
CHUNK_ID = "chunk_id"
FILE_ID = "file_id"
CONTENT = "content"
CLASSIFICATION = "classification"
CHUNK_INDEX = "chunk_index"
METADATA = "metadata"
EMBEDDING = "embedding"

# 向量维度（Qwen text-embedding-v3 默认输出维度）
EMBEDDING_DIM = 1536


class MilvusStore(VectorStore):
    """Milvus 向量存储实现"""

    def __init__(self) -> None:
        self._host = settings.milvus_host
        self._port = settings.milvus_port
        self._db_name = settings.milvus_db_name
        self._collection_name = settings.milvus_collection
        self._collection: Optional[Collection] = None

    def _connect(self) -> None:
        """建立 Milvus 连接"""
        connections.connect(
            alias="default",
            host=self._host,
            port=self._port,
            db_name=self._db_name,
        )

    async def ensure_collection(self) -> None:
        """确保 Collection 存在，不存在则创建"""
        self._connect()

        if utility.has_collection(self._collection_name):
            self._collection = Collection(self._collection_name)
            self._collection.load()
            logger.info("Milvus collection loaded", collection=self._collection_name)
            return

        # 定义 Schema
        fields = [
            FieldSchema(name=CHUNK_ID, dtype=DataType.VARCHAR, max_length=36, is_primary=True),
            FieldSchema(name=FILE_ID, dtype=DataType.VARCHAR, max_length=36),
            FieldSchema(name=CONTENT, dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name=CLASSIFICATION, dtype=DataType.VARCHAR, max_length=20),
            FieldSchema(name=CHUNK_INDEX, dtype=DataType.INT64),
            FieldSchema(name=METADATA, dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(
                name=EMBEDDING,
                dtype=DataType.FLOAT_VECTOR,
                dim=EMBEDDING_DIM,
            ),
        ]
        schema = CollectionSchema(fields=fields, description="需求文档分块向量集合")

        self._collection = Collection(
            name=self._collection_name,
            schema=schema,
        )

        # 创建 HNSW 向量索引（余弦相似度）
        self._collection.create_index(
            field_name=EMBEDDING,
            index_params={
                "metric_type": "COSINE",
                "index_type": "HNSW",
                "params": {"M": 16, "efConstruction": 200},
            },
        )

        # 创建标量索引（用于过滤）
        self._collection.create_index(
            field_name=CLASSIFICATION,
            index_params={"index_type": "Trie"},
        )
        self._collection.create_index(
            field_name=FILE_ID,
            index_params={"index_type": "Trie"},
        )

        self._collection.load()
        logger.info("Milvus collection created", collection=self._collection_name)

    def _get_collection(self) -> Collection:
        """获取已加载的 Collection"""
        if self._collection is None:
            self._connect()
            self._collection = Collection(self._collection_name)
            self._collection.load()
        return self._collection

    async def add_nodes(self, nodes: list[dict]) -> int:
        """批量插入向量节点"""
        if not nodes:
            return 0

        collection = self._get_collection()

        # 构建插入数据
        chunk_ids = [n["chunk_id"] for n in nodes]
        file_ids = [n["file_id"] for n in nodes]
        contents = [n["content"][:65000] for n in nodes]  # 防止超长
        classifications = [n["classification"] for n in nodes]
        chunk_indexes = [n["chunk_index"] for n in nodes]
        metadatas = [json.dumps(n.get("metadata", {}), ensure_ascii=False) for n in nodes]
        embeddings = [n["embedding"] for n in nodes]

        collection.insert([
            chunk_ids,
            file_ids,
            contents,
            classifications,
            chunk_indexes,
            metadatas,
            embeddings,
        ])
        collection.flush()

        logger.info("Nodes inserted into Milvus", count=len(nodes))
        return len(nodes)

    async def search(
        self,
        query_embedding: list[float],
        top_k: int,
        classifications: list[str],
        file_ids: Optional[list[str]] = None,
    ) -> list[dict]:
        """向量相似度检索（含密级权限过滤）"""
        collection = self._get_collection()

        # 构建过滤表达式
        cls_filter = " || ".join([f'{CLASSIFICATION} == "{c}"' for c in classifications])
        filter_expr = f"({cls_filter})"

        if file_ids:
            fid_filter = " || ".join([f'{FILE_ID} == "{fid}"' for fid in file_ids])
            filter_expr = f"{filter_expr} && ({fid_filter})"

        results = collection.search(
            data=[query_embedding],
            anns_field=EMBEDDING,
            param={"metric_type": "COSINE", "params": {"ef": 64}},
            limit=top_k,
            expr=filter_expr,
            output_fields=[CHUNK_ID, FILE_ID, CONTENT, CLASSIFICATION, CHUNK_INDEX, METADATA],
        )

        output = []
        for hits in results:
            for hit in hits:
                metadata = {}
                try:
                    metadata = json.loads(hit.entity.get(METADATA, "{}"))
                except Exception:
                    pass

                output.append({
                    "chunk_id": hit.entity.get(CHUNK_ID),
                    "file_id": hit.entity.get(FILE_ID),
                    "content": hit.entity.get(CONTENT),
                    "classification": hit.entity.get(CLASSIFICATION),
                    "chunk_index": hit.entity.get(CHUNK_INDEX),
                    "metadata": metadata,
                    "score": hit.score,
                    # 保存 embedding 供 MMR 使用（若需要则单独查询）
                    "embedding": None,
                })

        return output

    async def delete_by_file_id(self, file_id: str) -> int:
        """按文件 ID 删除所有 chunks"""
        collection = self._get_collection()
        expr = f'{FILE_ID} == "{file_id}"'
        result = collection.delete(expr)
        collection.flush()
        logger.info("Chunks deleted from Milvus", file_id=file_id, count=result.delete_count)
        return result.delete_count
