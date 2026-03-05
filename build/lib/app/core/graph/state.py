"""
LangGraph RAG 图状态定义
使用不可变 TypedDict 表示图的状态
"""
from typing import Optional, TypedDict


class RagState(TypedDict):
    """RAG 图状态（不可变 TypedDict，每个节点返回新状态）"""

    # 用户输入
    question: str
    session_id: Optional[str]

    # 查询向量（由 retrieve 节点填充，供 MMR 使用）
    query_embedding: Optional[list[float]]

    # 用户权限级别（unclassified / secret / confidential）
    user_permission: str

    # 允许访问的密级列表（由 user_permission 派生）
    accessible_classifications: list[str]

    # 检索节点输出（top_k 候选）
    retrieved_nodes: list[dict]

    # MMR 节点输出（多样性筛选后，top_n 个）
    mmr_nodes: list[dict]

    # 重排序节点输出（最终精排结果）
    reranked_nodes: list[dict]

    # 质量评分（取最终节点的最高相似度分）
    quality_score: float

    # 最终生成的答案
    answer: str

    # 来源文档引用
    sources: list[dict]

    # 是否命中敏感词
    sensitive_hit: bool

    # 敏感词提示消息
    sensitive_hint: Optional[str]

    # 知识库中无相关文档
    no_result: bool
