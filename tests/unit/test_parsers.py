"""
解析器单元测试
"""
import pytest

from app.core.parsers.md_parser import MarkdownParser


class TestMarkdownParser:
    """Markdown 解析器测试"""

    @pytest.fixture
    def parser(self):
        return MarkdownParser()

    def test_supported_format(self, parser):
        assert parser.supported_format == "md"

    @pytest.mark.asyncio
    async def test_parse_basic(self, parser):
        """测试基本 Markdown 解析"""
        content = "# 标题\n\n这是内容。\n\n## 二级标题\n\n更多内容。"
        data = content.encode("utf-8")
        docs = await parser.parse(data, "test.md")
        assert len(docs) == 1
        assert "标题" in docs[0].text
        assert docs[0].metadata["filename"] == "test.md"
        assert docs[0].metadata["source"] == "md"

    @pytest.mark.asyncio
    async def test_parse_empty(self, parser):
        """测试空文件"""
        docs = await parser.parse(b"", "empty.md")
        assert docs == []

    @pytest.mark.asyncio
    async def test_parse_gbk_encoding(self, parser):
        """测试 GBK 编码文件"""
        content = "中文内容测试"
        data = content.encode("gbk")
        docs = await parser.parse(data, "gbk.md")
        assert len(docs) == 1
        assert "中文内容" in docs[0].text
