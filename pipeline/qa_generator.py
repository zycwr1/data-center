"""FAQ 问答对生成器"""
import json, logging, re
from openai import AsyncOpenAI
from config import settings

logger = logging.getLogger(__name__)

QA_PROMPT = """从以下文本中生成 {count} 个高质量 FAQ 问答对。格式：
[{{"q": "问题", "a": "答案"}}]
只输出 JSON 数组。"""

class QAGenerator:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            self._client = AsyncOpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)
        return self._client

    async def generate(self, text: str, count: int = 10) -> list[dict]:
        if len(text) > 4000:
            text = text[:4000]
        client = self._get_client()
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "system", "content": QA_PROMPT.format(count=count)}, {"role": "user", "content": text}],
            temperature=0.3, max_tokens=2048,
        )
        raw = response.choices[0].message.content or "[]"
        try:
            m = re.search(r'\[[\s\S]*\]', raw)
            return json.loads(m.group()) if m else []
        except json.JSONDecodeError:
            return []
