"""
解析器注册表
按文件格式映射到对应的解析器实现，支持动态注册新格式
"""
from typing import Optional

from app.core.parsers.base import DocumentParser


class ParserRegistry:
    """文档解析器注册表（扩展点：新格式只需 register 即可）"""

    _registry: dict[str, DocumentParser] = {}

    @classmethod
    def register(cls, fmt: str, parser: DocumentParser) -> None:
        """注册文件格式解析器"""
        cls._registry[fmt.lower()] = parser

    @classmethod
    def get(cls, fmt: str) -> Optional[DocumentParser]:
        """按文件格式获取解析器"""
        return cls._registry.get(fmt.lower())

    @classmethod
    def supported_formats(cls) -> list[str]:
        """返回所有已注册的文件格式"""
        return list(cls._registry.keys())


def setup_parsers() -> None:
    """初始化并注册所有内置解析器"""
    from app.core.parsers.pdf_parser import PdfParser
    from app.core.parsers.docx_parser import DocxParser
    from app.core.parsers.doc_parser import DocParser
    from app.core.parsers.md_parser import MarkdownParser

    ParserRegistry.register("pdf", PdfParser())
    ParserRegistry.register("docx", DocxParser())
    ParserRegistry.register("doc", DocParser())
    ParserRegistry.register("md", MarkdownParser())
