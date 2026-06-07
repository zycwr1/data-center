# 数据清洗中心 (Data Center)

为智能客服供给结构化知识数据：文档导入 → 实体抽取 → QA 生成 → 知识库导出。

## 功能

- 📄 **多格式导入** — PDF / Word / Excel / Markdown / TXT
- 🔍 **实体抽取** — 产品名、价格、政策条款、日期、联系方式
- ❓ **FAQ 生成** — 政策文本 → 自动生成问答对
- 📦 **多格式导出** — Markdown / JSON / CSV，可直接导入客服知识库

## 架构

```
文档文件 → DocumentLoader → 纯文本
                              ↓
                         EntityExtractor → 结构化实体
                              ↓
                          QAGenerator → FAQ 问答对
                              ↓
                       KnowledgeExporter → 客服知识库
```

## 快速开始

```bash
pip install -r requirements.txt
cp .env.example .env   # 编辑填入 LLM API Key
python api/server.py    # 启动在 :9002
```

## MCP 工具

| 工具 | 说明 |
|------|------|
| `import_document` | 导入并解析文档 |
| `extract_entities` | 抽取结构化实体 |
| `generate_qa_pairs` | 从文本生成 FAQ |
| `export_knowledge` | 导出为知识库格式 |

## 接入 Orchestrator

在项目四 `.env` 中配置：
```
DATA_CENTER_URL=http://localhost:9002
```
