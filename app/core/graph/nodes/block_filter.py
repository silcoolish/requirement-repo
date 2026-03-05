"""
屏蔽词过滤节点
替换 LLM 生成回答中的屏蔽词内容
"""
import structlog

from app.core.graph.state import RagState

logger = structlog.get_logger(__name__)


async def block_filter_node(
    state: RagState,
    blocked_words: list[dict],
) -> RagState:
    """
    屏蔽词过滤节点
    :param state: 当前图状态
    :param blocked_words: 屏蔽词列表（含 word 和 replacement 字段）
    :return: 过滤后的状态（answer 中的屏蔽词已被替换）
    """
    answer = state.get("answer", "")

    if not answer or not blocked_words:
        return state

    filtered_answer = answer
    replaced_count = 0

    for word_info in blocked_words:
        word = word_info.get("word", "")
        replacement = word_info.get("replacement", "***")
        if word and word in filtered_answer:
            filtered_answer = filtered_answer.replace(word, replacement)
            replaced_count += 1

    if replaced_count > 0:
        logger.info("Blocked words filtered from answer", replaced_count=replaced_count)

    return {
        **state,
        "answer": filtered_answer,
    }
