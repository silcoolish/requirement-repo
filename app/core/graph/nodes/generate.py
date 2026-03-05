"""
LLM 生成节点
调用 Deepseek 模型基于检索到的上下文生成答案
"""
import structlog
from openai import AsyncOpenAI

from app.config.settings import get_settings
from app.core.graph.state import RagState

logger = structlog.get_logger(__name__)
settings = get_settings()

# RAG 系统提示词（中文回答，引用来源）
SYSTEM_PROMPT = """你是一个专业的需求文档助手。请根据以下提供的参考文档回答用户的问题。

要求：
1. 答案必须基于参考文档中的内容，不得凭空捏造
2. 如果参考文档中没有足够信息，请如实说明
3. 回答要简洁清晰，使用中文
4. 如果有多个相关文档，综合所有信息给出完整答案
"""

CONTEXT_TEMPLATE = """参考文档：
{context}

用户问题：{question}

请根据以上参考文档回答用户的问题："""


async def generate_node(
    state: RagState,
    llm_model: str,
    temperature: float = 0.1,
    max_tokens: int = 2048,
) -> RagState:
    """
    LLM 生成节点
    :param state: 当前图状态
    :param llm_model: Deepseek 模型名称
    :param temperature: 温度参数
    :param max_tokens: 最大生成 Token 数
    :return: 更新后的状态（包含 answer 和 sources）
    """
    reranked_nodes = state["reranked_nodes"]
    question = state["question"]

    # 构建上下文（合并所有检索到的文档内容）
    context_parts = []
    for i, node in enumerate(reranked_nodes, start=1):
        filename = node.get("metadata", {}).get("filename", "未知文件")
        content = node.get("content", "")
        context_parts.append(f"[文档{i}] {filename}\n{content}")

    context = "\n\n".join(context_parts)
    prompt = CONTEXT_TEMPLATE.format(context=context, question=question)

    # 调用 Deepseek API
    client = AsyncOpenAI(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
    )

    try:
        response = await client.chat.completions.create(
            model=llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        answer = response.choices[0].message.content or ""
    except Exception as e:
        logger.error("LLM generation failed", error=str(e))
        answer = "抱歉，回答生成失败，请稍后重试。"

    # 构建来源引用列表
    sources = []
    for node in reranked_nodes:
        metadata = node.get("metadata", {})
        sources.append({
            "file_id": node.get("file_id", ""),
            "filename": metadata.get("filename", ""),
            "chunk_index": node.get("chunk_index", 0),
            "content_snippet": (node.get("content") or "")[:200],
            "classification": node.get("classification", "unclassified"),
            "score": node.get("rerank_score") or node.get("score") or 0.0,
        })

    logger.info("LLM generation completed", answer_length=len(answer))

    return {
        **state,
        "answer": answer,
        "sources": sources,
    }
