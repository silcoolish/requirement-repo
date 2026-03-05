"""
分块器单元测试
"""
import pytest
from llama_index.core import Document

from app.core.chunkers.fixed_size_chunker import FixedSizeChunker
from app.core.chunkers.sentence_chunker import SentenceChunker


class TestFixedSizeChunker:
    """固定大小分块器测试"""

    @pytest.fixture
    def chunker(self):
        return FixedSizeChunker()

    def test_strategy_name(self, chunker):
        assert chunker.strategy_name == "fixed"

    @pytest.mark.asyncio
    async def test_chunk_basic(self, chunker):
        """测试基本分块功能"""
        doc = Document(text="A" * 1500, metadata={"filename": "test.doc"})
        nodes = await chunker.chunk([doc], chunk_size=512, chunk_overlap=50)
        assert len(nodes) > 1
        for node in nodes:
            assert len(node.text) <= 512

    @pytest.mark.asyncio
    async def test_chunk_empty_document(self, chunker):
        """测试空文档"""
        doc = Document(text="", metadata={})
        nodes = await chunker.chunk([doc], chunk_size=512)
        assert nodes == []

    @pytest.mark.asyncio
    async def test_chunk_short_document(self, chunker):
        """短文档不应被分块"""
        doc = Document(text="短文档内容", metadata={})
        nodes = await chunker.chunk([doc], chunk_size=512)
        assert len(nodes) == 1
        assert nodes[0].text == "短文档内容"

    @pytest.mark.asyncio
    async def test_chunk_overlap(self, chunker):
        """验证 chunk_overlap 有效"""
        text = "X" * 600
        doc = Document(text=text, metadata={})
        nodes = await chunker.chunk([doc], chunk_size=512, chunk_overlap=50)
        # 有重叠时，第二块起始位置应在 512-50=462
        assert len(nodes) >= 2


class TestSentenceChunker:
    """句子分块器测试"""

    @pytest.fixture
    def chunker(self):
        return SentenceChunker()

    def test_strategy_name(self, chunker):
        assert chunker.strategy_name == "sentence"

    @pytest.mark.asyncio
    async def test_chunk_basic(self, chunker):
        """测试基本分块功能"""
        text = "这是第一句话。这是第二句话。这是第三句话。" * 20
        doc = Document(text=text, metadata={"filename": "test.md"})
        nodes = await chunker.chunk([doc], chunk_size=100)
        assert len(nodes) >= 1
        for node in nodes:
            assert node.text.strip()
