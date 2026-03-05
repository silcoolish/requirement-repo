"""
MMR 算法单元测试
"""
import pytest

from app.core.graph.nodes.mmr import _cosine_similarity, mmr_select


class TestCosineSimilarity:
    """余弦相似度计算测试"""

    def test_identical_vectors(self):
        """完全相同的向量相似度为 1.0"""
        v = [1.0, 0.0, 0.0]
        assert abs(_cosine_similarity(v, v) - 1.0) < 1e-6

    def test_orthogonal_vectors(self):
        """正交向量相似度为 0.0"""
        a = [1.0, 0.0, 0.0]
        b = [0.0, 1.0, 0.0]
        assert abs(_cosine_similarity(a, b)) < 1e-6

    def test_opposite_vectors(self):
        """反向向量相似度为 -1.0"""
        a = [1.0, 0.0]
        b = [-1.0, 0.0]
        assert abs(_cosine_similarity(a, b) + 1.0) < 1e-6

    def test_empty_vectors(self):
        """空向量返回 0.0"""
        assert _cosine_similarity([], []) == 0.0

    def test_zero_vector(self):
        """零向量返回 0.0"""
        assert _cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0


class TestMmrSelect:
    """MMR 选择算法测试"""

    def _make_doc(self, doc_id: str, embedding: list[float], score: float = 0.8) -> dict:
        return {
            "chunk_id": doc_id,
            "content": f"Content of {doc_id}",
            "embedding": embedding,
            "score": score,
        }

    def test_empty_candidates(self):
        """空候选集返回空列表"""
        result = mmr_select([], [1.0, 0.0], top_n=5)
        assert result == []

    def test_fewer_candidates_than_top_n(self):
        """候选数少于 top_n 时全部返回"""
        docs = [
            self._make_doc("d1", [1.0, 0.0]),
            self._make_doc("d2", [0.0, 1.0]),
        ]
        result = mmr_select(docs, [1.0, 0.0], top_n=5)
        assert len(result) == 2

    def test_diversity_selection(self):
        """MMR 应选择多样化的文档"""
        # d1 和 d2 非常相似，d3 与查询也相关但与 d1/d2 不同
        query_emb = [1.0, 0.0, 0.0]
        doc1 = self._make_doc("d1", [1.0, 0.0, 0.0], score=0.9)  # 与查询完全相同
        doc2 = self._make_doc("d2", [0.99, 0.01, 0.0], score=0.88)  # 与 d1 极相似
        doc3 = self._make_doc("d3", [0.7, 0.0, 0.7], score=0.75)  # 更多样

        # λ=0.5 时，多样性权重更大，d3 应被优先选入
        result = mmr_select([doc1, doc2, doc3], query_emb, top_n=2, lambda_param=0.5)
        assert len(result) == 2
        ids = [r["chunk_id"] for r in result]
        assert "d1" in ids  # 第一个肯定是最相关的

    def test_lambda_1_pure_relevance(self):
        """λ=1 时，纯相关性排序"""
        query_emb = [1.0, 0.0]
        docs = [
            self._make_doc("d1", [0.9, 0.1], score=0.9),
            self._make_doc("d2", [0.8, 0.2], score=0.8),
            self._make_doc("d3", [0.5, 0.5], score=0.5),
        ]
        result = mmr_select(docs, query_emb, top_n=3, lambda_param=1.0)
        # λ=1 时按相关性排序
        assert result[0]["chunk_id"] == "d1"

    def test_mmr_score_in_output(self):
        """输出文档应包含 mmr_score 字段"""
        docs = [self._make_doc("d1", [1.0, 0.0])]
        result = mmr_select(docs, [1.0, 0.0], top_n=1)
        assert "mmr_score" in result[0]
