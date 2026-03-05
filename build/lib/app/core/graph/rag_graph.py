"""
LangGraph RAG 主图定义
编排 RAG 流程的所有节点
流程：sensitive_check → retrieve → mmr → rerank → quality_score → generate → block_filter
"""
from functools import partial
from typing import Any

import structlog
from langgraph.graph import END, StateGraph

from app.core.graph.nodes.block_filter import block_filter_node
from app.core.graph.nodes.generate import generate_node
from app.core.graph.nodes.mmr import mmr_node
from app.core.graph.nodes.quality_score import quality_score_node
from app.core.graph.nodes.rerank import rerank_node
from app.core.graph.nodes.retrieve import retrieve_node
from app.core.graph.nodes.sensitive_check import sensitive_check_node
from app.core.graph.state import RagState
from app.core.retriever.hybrid_retriever import HybridRetriever
from app.core.reranker.qwen_reranker import QwenReranker

logger = structlog.get_logger(__name__)


def build_rag_graph(
    retriever: HybridRetriever,
    reranker: QwenReranker,
    config: dict[str, Any],
    sensitive_words: list[dict],
    blocked_words: list[dict],
    query_embedding: list[float],
):
    """
    构建 LangGraph RAG 流程图
    :param retriever: 混合检索器
    :param reranker: Qwen 重排序器
    :param config: 系统配置字典（从 ConfigService 获取）
    :param sensitive_words: 敏感词列表
    :param blocked_words: 屏蔽词列表
    :param query_embedding: 查询向量（在图外预先计算）
    :return: 编译好的图
    """
    # 从配置中读取各参数
    top_k = int(config.get("retrieval.top_k", 20))
    hybrid_enabled = bool(config.get("retrieval.hybrid.enabled", True))
    mmr_enabled = bool(config.get("retrieval.mmr.enabled", True))
    mmr_top_n = int(config.get("retrieval.mmr.top_n", 10))
    mmr_lambda = float(config.get("retrieval.mmr.lambda", 0.6))
    rerank_enabled = bool(config.get("retrieval.rerank.enabled", True))
    rerank_top_n = int(config.get("retrieval.rerank.top_n", 5))
    quality_threshold = float(config.get("retrieval.quality_score.threshold", 0.5))
    llm_model = str(config.get("llm.model", "deepseek-chat"))
    temperature = float(config.get("llm.temperature", 0.1))
    max_tokens = int(config.get("llm.max_tokens", 2048))

    graph = StateGraph(RagState)

    # 节点1：敏感词检测
    graph.add_node(
        "sensitive_check",
        partial(sensitive_check_node, sensitive_words=sensitive_words),
    )

    # 节点2：检索
    graph.add_node(
        "retrieve",
        partial(
            retrieve_node,
            retriever=retriever,
            query_embedding=query_embedding,
            top_k=top_k,
            hybrid_enabled=hybrid_enabled,
        ),
    )

    # 节点3：MMR 多样性排序
    graph.add_node(
        "mmr",
        partial(
            mmr_node,
            mmr_enabled=mmr_enabled,
            top_n=mmr_top_n,
            lambda_param=mmr_lambda,
        ),
    )

    # 节点4：重排序
    graph.add_node(
        "rerank",
        partial(
            rerank_node,
            reranker=reranker,
            rerank_enabled=rerank_enabled,
            top_n=rerank_top_n,
        ),
    )

    # 节点5：质量评分
    graph.add_node(
        "quality_score",
        partial(quality_score_node, threshold=quality_threshold),
    )

    # 节点6：LLM 生成
    graph.add_node(
        "generate",
        partial(
            generate_node,
            llm_model=llm_model,
            temperature=temperature,
            max_tokens=max_tokens,
        ),
    )

    # 节点7：屏蔽词过滤
    graph.add_node(
        "block_filter",
        partial(block_filter_node, blocked_words=blocked_words),
    )

    # 边定义
    graph.set_entry_point("sensitive_check")

    # 敏感词命中时直接结束
    graph.add_conditional_edges(
        "sensitive_check",
        lambda state: "end" if state.get("sensitive_hit") else "retrieve",
        {"end": END, "retrieve": "retrieve"},
    )

    graph.add_edge("retrieve", "mmr")
    graph.add_edge("mmr", "rerank")
    graph.add_edge("rerank", "quality_score")

    # 质量评分低于阈值时直接结束（已在节点中设置 answer）
    graph.add_conditional_edges(
        "quality_score",
        lambda state: "end" if state.get("no_result") else "generate",
        {"end": END, "generate": "generate"},
    )

    graph.add_edge("generate", "block_filter")
    graph.add_edge("block_filter", END)

    return graph.compile()
