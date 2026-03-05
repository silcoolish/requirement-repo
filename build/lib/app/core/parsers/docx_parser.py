"""
DOCX 文档解析器
使用 python-docx 解析 Word 文件
"""
import io

import structlog
from docx import Document as DocxDocument
from llama_index.core import Document

from app.core.parsers.base import DocumentParser

logger = structlog.get_logger(__name__)


class DocxParser(DocumentParser):
    """DOCX 文件解析器"""

    @property
    def supported_format(self) -> str:
        return "docx"

    async def parse(self, data: bytes, filename: str) -> list[Document]:
        """解析 DOCX 文件，按段落合并后返回单个或多个 Document"""
        try:
            doc = DocxDocument(io.BytesIO(data))
            paragraphs = []
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    paragraphs.append(text)

            # 合并所有段落为完整文本，保留换行
            full_text = "\n".join(paragraphs)
            if not full_text.strip():
                return []

            document = Document(
                text=full_text,
                metadata={
                    "filename": filename,
                    "source": "docx",
                    "paragraph_count": len(paragraphs),
                },
            )
            logger.info("DOCX parsed", filename=filename, paragraphs=len(paragraphs))
            return [document]
        except Exception as e:
            logger.error("DOCX parse failed", filename=filename, error=str(e))
            raise
