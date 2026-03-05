"""
MMR 多样性排序节点
Maximal Marginal Relevance：在保证相关性的同时提升结果多样性
避免检索结果中出现大量语义重复的文档

算法：
    已选集合 S = []，候选集合 C = retrieved_nodes
    while len(S) < mmr_top_n and C 非空:
        score(d) = λ × sim(d, query) - (1-λ) × max{sim(d, s) | s ∈ S}
        选出 score 最高的 d* 加入 S，从 C 中移除

    λ → 1: 偏向相关性
    λ → 0: 偏向多样性
    默认 λ = 0.6
"""
import math
from typing import Optional

import structlog

from app.core.graph.state import RagState

logger = structlog.get_logger(__name__)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """
    计算两个向量的余弦相似度
    :param a: 向量 a
    :param b: 向量 b
    :return: 余弦相似度（-1.0 ~ 1.0）
    """
    if not a or not b or len(a) != len(b):
        return 0.0

    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)


def mmr_select(
    candidates: list[dict],
    query_embedding: list[float],
    top_n: int,
    lambda_param: float = 0.6,
) -> list[dict]:
    """
    MMR 选择算法（纯内存计算，无外部依赖）
    :param candidates: 候选文档列表（需含 embedding 或 score 字段）
    :param query_embedding: 查询向量
    :param top_n: 选择数量
    :param lambda_param: λ 参数（0~1）
    :return: MMR 筛选后的文档列表
    """
    if not candidates:
        return []

    if top_n >= len(candidates):
        return candidates

    selected: list[dict] = []
    remaining = list(candidates)

    while len(selected) < top_n and remaining:
        best_score = float("-inf")
        best_doc: Optional[dict] = None

        for doc in remaining:
            # 与查询的相关性分数
            # 优先使用预先计算的 score（来自向量检索），再尝试 embedding 计算
            doc_embedding = doc.get("embedding")
            if doc_embedding:
                relevance = _cosine_similarity(doc_embedding, query_embedding)
            else:
                # 若无 embedding，退化为使用已归一化的 score
                relevance = float(doc.get("score", 0.0))

            # 与已选集合的最大相似度（多样性惩罚）
            if selected:
                max_sim_to_selected = max(
                    _cosine_similarity(
                        doc.get("embedding") or [],
                        sel.get("embedding") or [],
                    )
                    for sel in selected
                )
            else:
                max_sim_to_selected = 0.0

            # MMR 分数
            mmr_score = lambda_param * relevance - (1 - lambda_param) * max_sim_to_selected

            if mmr_score > best_score:
                best_score = mmr_score
                best_doc = doc

        if best_doc is not None:
            selected.append({**best_doc, "mmr_score": best_score})
            remaining.remove(best_doc)

    return selected


async def mmr_node(
    state: RagState,
    mmr_enabled: bool,
    top_n: int,
    lambda_param: float = 0.6,
) -> RagState:
    """
    MMR 排序节点
    :param state: 当前图状态
    :param mmr_enabled: 是否启用 MMR（来自后台配置）
    :param top_n: MMR 输出数量
    :param lambda_param: λ 参数
    :return: 更新后的状态（包含 mmr_nodes）
    """
    retrieved_nodes = state["retrieved_nodes"]
    query_embedding = state.get("query_embedding") or []

    if not mmr_enabled:
        # MMR 关闭时直接透传，取前 top_n 个
        mmr_result = retrieved_nodes[:top_n]
        logger.info("MMR disabled, passing through", count=len(mmr_result))
    else:
        mmr_result = mmr_select(
            candidates=retrieved_nodes,
            query_embedding=query_embedding,
            top_n=top_n,
            lambda_param=lambda_param,
        )
        logger.info(
            "MMR completed",
            input_count=len(retrieved_nodes),
            output_count=len(mmr_result),
            lambda_param=lambda_param,
        )

    return {
        **state,
        "mmr_nodes": mmr_result,
    }
