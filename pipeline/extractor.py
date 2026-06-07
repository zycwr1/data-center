"""实体抽取器 — 从文本中抽取结构化信息"""
import json, logging, re
from openai import AsyncOpenAI
from config import settings

logger = logging.getLogger(__name__)

EXTRACT_PROMPT = """从以下文本中抽取实体，输出 JSON：
{{
  "products": [{{"name": "", "price": "", "spec": ""}}],
  "policies": [{{"title": "", "content": "", "category": ""}}],
  "dates": [{{"description": "", "date": ""}}],
  "contacts": [{{"type": "", "value": ""}}]
}}
只输出 JSON。"""

class EntityExtractor:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            self._client = AsyncOpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)
        return self._client

    async def extract(self, text: str, entity_types: list[str] | None = None) -> dict:
        if len(text) > 4000:
            text = text[:4000]  # Truncate for LLM
        client = self._get_client()
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "system", "content": EXTRACT_PROMPT}, {"role": "user", "content": text}],
            temperature=0.1, max_tokens=1024,
        )
        raw = response.choices[0].message.content or "{}"
        try:
            m = re.search(r'\{[\s\S]*\}', raw)
            return json.loads(m.group()) if m else {"error": "parse failed"}
        except json.JSONDecodeError:
            return {"error": "json parse failed", "raw": raw[:200]}
