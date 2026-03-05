"""
检索节点
调用 HybridRetriever 进行检索，返回 top_k 候选文档
"""
import structlog

from app.core.graph.state import RagState
from app.core.retriever.hybrid_retriever import HybridRetriever

logger = structlog.get_logger(__name__)


async def retrieve_node(
    state: RagState,
    retriever: HybridRetriever,
    query_embedding: list[float],
    top_k: int,
    hybrid_enabled: bool,
) -> RagState:
    """
    检索节点
    :param state: 当前图状态
    :param retriever: 混合检索器实例
    :param query_embedding: 查询向量
    :param top_k: 初始检索数量
    :param hybrid_enabled: 是否启用混合检索
    :return: 更新后的状态（包含 retrieved_nodes 和 query_embedding）
    """
    classifications = state["accessible_classifications"]
    question = state["question"]

    retrieved = await retriever.retrieve(
        query=question,
        query_embedding=query_embedding,
        top_k=top_k,
        classifications=classifications,
        hybrid_enabled=hybrid_enabled,
    )

    logger.info("Retrieve node completed", result_count=len(retrieved))

    return {
        **state,
        "query_embedding": query_embedding,
        "retrieved_nodes": retrieved,
        "mmr_nodes": [],
        "reranked_nodes": [],
    }
