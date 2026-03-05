"""
Markdown 文档解析器
直接读取 Markdown 文本内容
"""
import structlog
from llama_index.core import Document

from app.core.parsers.base import DocumentParser

logger = structlog.get_logger(__name__)


class MarkdownParser(DocumentParser):
    """Markdown 文件解析器"""

    @property
    def supported_format(self) -> str:
        return "md"

    async def parse(self, data: bytes, filename: str) -> list[Document]:
        """解析 Markdown 文件"""
        try:
            # 尝试 UTF-8 解码，失败则回退到 GBK（兼容中文 Windows 环境）
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                text = data.decode("gbk", errors="replace")

            text = text.strip()
            if not text:
                return []

            document = Document(
                text=text,
                metadata={
                    "filename": filename,
                    "source": "md",
                },
            )
            logger.info("Markdown parsed", filename=filename, text_length=len(text))
            return [document]
        except Exception as e:
            logger.error("Markdown parse failed", filename=filename, error=str(e))
            raise
