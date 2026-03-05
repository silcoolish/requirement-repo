"""
重排序节点
调用 Qwen Reranker 对 MMR 结果进行精排
"""
import structlog

from app.core.graph.state import RagState
from app.core.reranker.qwen_reranker import QwenReranker

logger = structlog.get_logger(__name__)


async def rerank_node(
    state: RagState,
    reranker: QwenReranker,
    rerank_enabled: bool,
    top_n: int,
) -> RagState:
    """
    重排序节点
    :param state: 当前图状态
    :param reranker: Qwen Reranker 实例
    :param rerank_enabled: 是否启用重排序（来自后台配置）
    :param top_n: 重排序后保留数量
    :return: 更新后的状态（包含 reranked_nodes）
    """
    mmr_nodes = state["mmr_nodes"]

    if not rerank_enabled or not mmr_nodes:
        reranked = mmr_nodes[:top_n]
        logger.info("Reranking disabled or no nodes, passing through", count=len(reranked))
    else:
        reranked = await reranker.rerank(
            query=state["question"],
            documents=mmr_nodes,
            top_n=top_n,
        )
        logger.info("Reranking completed", output_count=len(reranked))

    return {
        **state,
        "reranked_nodes": reranked,
    }
