"""
DOC 文档解析器（旧版 Word）
使用 mammoth 将 .doc 转为文本后解析
注意：mammoth 主要处理 .docx，对 .doc 兼容性有限
生产环境可考虑安装 LibreOffice 先转换为 .docx 再处理
"""
import io

import mammoth
import structlog
from llama_index.core import Document

from app.core.parsers.base import DocumentParser

logger = structlog.get_logger(__name__)


class DocParser(DocumentParser):
    """DOC 文件解析器（通过 mammoth 提取文本）"""

    @property
    def supported_format(self) -> str:
        return "doc"

    async def parse(self, data: bytes, filename: str) -> list[Document]:
        """解析 DOC 文件，提取纯文本"""
        try:
            result = mammoth.extract_raw_text(io.BytesIO(data))
            text = result.value.strip()

            if not text:
                logger.warning("DOC parsed but no text extracted", filename=filename)
                return []

            document = Document(
                text=text,
                metadata={
                    "filename": filename,
                    "source": "doc",
                },
            )
            logger.info("DOC parsed", filename=filename, text_length=len(text))
            return [document]
        except Exception as e:
            logger.error("DOC parse failed", filename=filename, error=str(e))
            raise
