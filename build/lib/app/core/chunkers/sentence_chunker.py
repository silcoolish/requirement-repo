"""
句子分块器（Markdown 文件默认策略）
基于句子边界进行分块，保持语义完整性
"""
import structlog
from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import TextNode

from app.core.chunkers.base import Chunker

logger = structlog.get_logger(__name__)


class SentenceChunker(Chunker):
    """基于句子边界的分块器"""

    @property
    def strategy_name(self) -> str:
        return "sentence"

    async def chunk(
        self,
        documents: list[Document],
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ) -> list[TextNode]:
        """使用 SentenceSplitter 按句子边界分块"""
        splitter = SentenceSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        nodes = splitter.get_nodes_from_documents(documents)
        logger.info(
            "Sentence chunking completed",
            doc_count=len(documents),
            node_count=len(nodes),
            chunk_size=chunk_size,
        )
        return nodes
