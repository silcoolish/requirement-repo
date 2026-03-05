"""
敏感词检测节点
检测用户输入中是否包含敏感词，命中时直接返回友好提示
"""
import structlog

from app.core.graph.state import RagState

logger = structlog.get_logger(__name__)


async def sensitive_check_node(state: RagState, sensitive_words: list[dict]) -> RagState:
    """
    敏感词检测节点
    :param state: 当前图状态
    :param sensitive_words: 敏感词列表（从数据库加载）
    :return: 更新后的状态
    """
    question = state["question"]

    for word_info in sensitive_words:
        word = word_info.get("word", "")
        if not word:
            continue
        if word in question:
            hint = word_info.get("hint") or "您的输入包含敏感内容，请修改后重试。"
            logger.info("Sensitive word detected", word=word)
            return {
                **state,
                "sensitive_hit": True,
                "sensitive_hint": hint,
                "answer": hint,
                "sources": [],
                "quality_score": 0.0,
                "no_result": False,
                "retrieved_nodes": [],
                "mmr_nodes": [],
                "reranked_nodes": [],
            }

    return {
        **state,
        "sensitive_hit": False,
        "sensitive_hint": None,
    }
