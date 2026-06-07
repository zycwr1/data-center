"""数据清洗中心 — MCP Server + FastAPI"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import MCPServer
from pipeline.loader import loader
from pipeline.extractor import EntityExtractor
from pipeline.qa_generator import QAGenerator
from pipeline.exporter import KnowledgeExporter
from config import settings

data_center = MCPServer(name="data_center", version="1.0.0")
extractor = EntityExtractor()
qa_generator = QAGenerator()

@data_center.tool("import_document", "导入文档（PDF/Word/Excel/Markdown/TXT）并提取文本", {
    "file_path": {"type": "string", "description": "文件路径"},
    "file_type": {"type": "string", "description": "文件类型", "enum": ["pdf", "docx", "xlsx", "md", "txt"]},
})
async def import_document(file_path: str, file_type: str) -> str:
    result = await loader.load(file_path)
    return f"📄 已导入: {result['name']}\n类型: {result['type']}\n字符数: {result['size']}\n内容预览: {result['text'][:200]}..."

@data_center.tool("extract_entities", "从文本中抽取实体（产品名、价格、政策条款、日期等）", {
    "text": {"type": "string", "description": "待抽取的文本"},
    "entity_types": {"type": "string", "description": "实体类型（逗号分隔）", "default": "products,policies,dates"},
})
async def extract_entities(text: str, entity_types: str = "products,policies,dates") -> str:
    types = [t.strip() for t in entity_types.split(",")]
    result = await extractor.extract(text, types)
    import json
    return f"🔍 实体抽取完成\n```json\n{json.dumps(result, ensure_ascii=False, indent=2)}\n```"

@data_center.tool("generate_qa_pairs", "从文档文本自动生成 FAQ 问答对", {
    "text": {"type": "string", "description": "文档/政策文本"},
    "count": {"type": "integer", "description": "生成数量", "default": 10},
})
async def generate_qa_pairs(text: str, count: int = 10) -> str:
    qa = await qa_generator.generate(text, count)
    md = KnowledgeExporter.to_markdown_faq(qa, "生成的FAQ")
    return md

@data_center.tool("export_knowledge", "导出清洗结果（Markdown/JSON/CSV）", {
    "data": {"type": "string", "description": "待导出数据（JSON格式的QA对）"},
    "format": {"type": "string", "description": "导出格式", "enum": ["markdown", "json", "csv"], "default": "markdown"},
})
async def export_knowledge(data: str, format: str = "markdown") -> str:
    import json
    try:
        qa = json.loads(data) if isinstance(data, str) else data
    except json.JSONDecodeError:
        qa = [{"q": "解析失败", "a": "数据格式无效"}]
    if format == "markdown":
        content = KnowledgeExporter.to_markdown_faq(qa)
    elif format == "csv":
        content = KnowledgeExporter.to_csv(qa)
    else:
        content = KnowledgeExporter.to_json(qa)
    return f"📦 导出完成 ({format}):\n\n{content[:2000]}"

if __name__ == "__main__":
    data_center.run_http(host=settings.host, port=settings.port)
