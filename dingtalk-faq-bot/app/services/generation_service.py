import httpx
from typing import List

from app.core.config import get_settings

SYSTEM_PROMPT = """你是一个公司内部产品FAQ助手。你的任务是根据提供的FAQ参考内容，回答用户关于公司产品的问题。

规则：
1. 只根据提供的FAQ参考内容回答，不要编造信息。
2. 如果参考内容不足以回答用户问题，请明确说"根据现有FAQ资料，我无法回答此问题"。
3. 回答要简洁、准确，使用友好的语气。
4. 如果参考内容包含多个相关FAQ，综合它们的信息给出完整回答。
5. 使用中文回答。"""


def generate_answer(question: str, context_faqs: List[dict]) -> str:
    """
    Generate an answer using DeepSeek with retrieved FAQ context.

    context_faqs: list of {"question": str, "answer": str, "score": float}
    """
    settings = get_settings()

    if not context_faqs:
        return ""

    context_text = "\n\n".join(
        f"【FAQ {i+1}】\n问题：{f['question']}\n答案：{f['answer']}"
        for i, f in enumerate(context_faqs)
    )

    user_prompt = f"""FAQ参考内容：
{context_text}

用户问题：{question}

请根据以上FAQ参考内容回答用户问题。"""

    try:
        resp = httpx.post(
            f"{settings.deepseek_base_url}/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.deepseek_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.deepseek_model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.3,
                "max_tokens": 1000,
            },
            timeout=30,
        )
        data = resp.json()
        if "choices" in data and len(data["choices"]) > 0:
            return data["choices"][0]["message"]["content"]
        return ""
    except Exception as e:
        return f"[生成回答失败: {str(e)}]"
