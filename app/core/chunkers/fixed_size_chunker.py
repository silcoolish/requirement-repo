"""
固定大小分块器（DOC 文件默认策略）
按固定字符数分块，适用于格式不规范的旧版文档
"""
import structlog
from llama_index.core import Document
from llama_index.core.node_parser import SimpleNodeParser
from llama_index.core.schema import TextNode

from app.core.chunkers.base import Chunker

logger = structlog.get_logger(__name__)


class FixedSizeChunker(Chunker):
    """固定大小分块器"""

    @property
    def strategy_name(self) -> str:
        return "fixed"

    async def chunk(
        self,
        documents: list[Document],
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ) -> list[TextNode]:
        """按固定字符数分块"""
        nodes = []
        for doc in documents:
            text = doc.text
            metadata = doc.metadata.copy()
            start = 0
            chunk_index = 0

            while start < len(text):
                end = min(start + chunk_size, len(text))
                chunk_text = text[start:end]

                node = TextNode(
                    text=chunk_text,
                    metadata={**metadata, "chunk_index": chunk_index},
                )
                nodes.append(node)
                chunk_index += 1

                # 下一块的起始位置（减去重叠）
                start = end - chunk_overlap if end < len(text) else end

        logger.info(
            "Fixed-size chunking completed",
            doc_count=len(documents),
            node_count=len(nodes),
            chunk_size=chunk_size,
        )
        return nodes
