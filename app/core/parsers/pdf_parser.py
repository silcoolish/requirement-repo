"""
PDF 文档解析器
使用 pypdf 解析 PDF 文件
"""
import io

import structlog
from llama_index.core import Document
from pypdf import PdfReader

from app.core.parsers.base import DocumentParser

logger = structlog.get_logger(__name__)


class PdfParser(DocumentParser):
    """PDF 文件解析器"""

    @property
    def supported_format(self) -> str:
        return "pdf"

    async def parse(self, data: bytes, filename: str) -> list[Document]:
        """解析 PDF 文件，按页拆分为 Document 列表"""
        documents = []
        try:
            reader = PdfReader(io.BytesIO(data))
            for page_num, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ""
                text = text.strip()
                if not text:
                    continue
                documents.append(
                    Document(
                        text=text,
                        metadata={
                            "filename": filename,
                            "page": page_num,
                            "total_pages": len(reader.pages),
                            "source": "pdf",
                        },
                    )
                )
            logger.info(
                "PDF parsed",
                filename=filename,
                pages=len(reader.pages),
                documents=len(documents),
            )
        except Exception as e:
            logger.error("PDF parse failed", filename=filename, error=str(e))
            raise
        return documents
