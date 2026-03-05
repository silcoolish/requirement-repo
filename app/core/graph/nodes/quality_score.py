"""
质量评分节点
计算检索质量分，低于阈值时返回"无关联文档"提示
"""
import structlog

from app.core.graph.state import RagState

logger = structlog.get_logger(__name__)

NO_RESULT_ANSWER = "抱歉，知识库中暂时没有找到与您问题相关的文档，请尝试换个方式描述或联系管理员补充相关文档。"


async def quality_score_node(
    state: RagState,
    threshold: float = 0.5,
) -> RagState:
    """
    质量评分节点
    :param state: 当前图状态
    :param threshold: 质量评分阈值（后台可配置）
    :return: 更新后的状态（包含 quality_score 和 no_result 标志）
    """
    reranked_nodes = state["reranked_nodes"]

    if not reranked_nodes:
        logger.info("Quality score: no nodes, marking as no_result")
        return {
            **state,
            "quality_score": 0.0,
            "no_result": True,
            "answer": NO_RESULT_ANSWER,
            "sources": [],
        }

    # 取最高分作为质量评分
    best_score = max(
        node.get("rerank_score") or node.get("score") or 0.0
        for node in reranked_nodes
    )

    quality_score = float(best_score)
    no_result = quality_score < threshold

    if no_result:
        logger.info(
            "Quality score below threshold",
            score=quality_score,
            threshold=threshold,
        )
        return {
            **state,
            "quality_score": quality_score,
            "no_result": True,
            "answer": NO_RESULT_ANSWER,
            "sources": [],
        }

    logger.info("Quality score passed", score=quality_score, threshold=threshold)
    return {
        **state,
        "quality_score": quality_score,
        "no_result": False,
    }
