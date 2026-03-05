"""
语义分块器（PDF/DOCX 文件默认策略）
基于语义边界进行分块，使用 TokenTextSplitter 尊重段落结构
"""
import structlog
from llama_index.core import Document
from llama_index.core.node_parser import TokenTextSplitter
from llama_index.core.schema import TextNode

from app.core.chunkers.base import Chunker

logger = structlog.get_logger(__name__)


class SemanticChunker(Chunker):
    """基于语义边界的分块器（用段落边界和 Token 限制结合）"""

    @property
    def strategy_name(self) -> str:
        return "semantic"

    async def chunk(
        self,
        documents: list[Document],
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ) -> list[TextNode]:
        """
        使用 TokenTextSplitter 进行语义感知分块
        优先在段落边界处切分，兼顾 chunk_size 限制
        """
        splitter = TokenTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separator="\n\n",        # 优先在段落边界切分
            backup_separators=["\n", "。", "！", "？", ".", "!", "?"],
        )
        nodes = splitter.get_nodes_from_documents(documents)
        logger.info(
            "Semantic chunking completed",
            doc_count=len(documents),
            node_count=len(nodes),
            chunk_size=chunk_size,
        )
        return nodes
