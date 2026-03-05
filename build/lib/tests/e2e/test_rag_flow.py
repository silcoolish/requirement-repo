"""
RAG 流程端到端测试
测试完整的上传→解析→问答流程（使用 Mock）
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestRagFlow:
    """RAG 完整流程测试"""

    @pytest.mark.asyncio
    async def test_sensitive_word_detection(self):
        """敏感词检测应阻断 RAG 流程"""
        from app.core.graph.nodes.sensitive_check import sensitive_check_node
        from app.core.graph.state import RagState

        state = RagState(
            question="这是一个包含测试敏感词的问题",
            session_id="test-session",
            query_embedding=[0.1] * 1536,
            user_permission="unclassified",
            accessible_classifications=["unclassified"],
            retrieved_nodes=[],
            mmr_nodes=[],
            reranked_nodes=[],
            quality_score=0.0,
            answer="",
            sources=[],
            sensitive_hit=False,
            sensitive_hint=None,
            no_result=False,
        )

        sensitive_words = [
            {"word": "测试敏感词", "hint": "您输入了敏感内容"}
        ]

        result = await sensitive_check_node(state, sensitive_words)
        assert result["sensitive_hit"] is True
        assert result["sensitive_hint"] == "您输入了敏感内容"

    @pytest.mark.asyncio
    async def test_no_result_when_quality_low(self):
        """质量评分低于阈值时应返回无结果"""
        from app.core.graph.nodes.quality_score import quality_score_node
        from app.core.graph.state import RagState

        state = RagState(
            question="测试问题",
            session_id="test",
            query_embedding=[0.1] * 1536,
            user_permission="unclassified",
            accessible_classifications=["unclassified"],
            retrieved_nodes=[],
            mmr_nodes=[],
            reranked_nodes=[{"score": 0.2, "content": "内容"}],
            quality_score=0.0,
            answer="",
            sources=[],
            sensitive_hit=False,
            sensitive_hint=None,
            no_result=False,
        )

        result = await quality_score_node(state, threshold=0.5)
        assert result["no_result"] is True
        assert result["quality_score"] == 0.2

    @pytest.mark.asyncio
    async def test_block_filter_replaces_words(self):
        """屏蔽词过滤应正确替换"""
        from app.core.graph.nodes.block_filter import block_filter_node
        from app.core.graph.state import RagState

        state: dict = {
            "question": "问题",
            "session_id": "test",
            "query_embedding": [],
            "user_permission": "unclassified",
            "accessible_classifications": ["unclassified"],
            "retrieved_nodes": [],
            "mmr_nodes": [],
            "reranked_nodes": [],
            "quality_score": 0.9,
            "answer": "这里有一个屏蔽词需要被替换",
            "sources": [],
            "sensitive_hit": False,
            "sensitive_hint": None,
            "no_result": False,
        }

        blocked_words = [{"word": "屏蔽词", "replacement": "***"}]
        result = await block_filter_node(state, blocked_words)
        assert "屏蔽词" not in result["answer"]
        assert "***" in result["answer"]
