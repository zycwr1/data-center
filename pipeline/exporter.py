"""知识库导出器 — 将清洗结果导出为不同格式"""
import json, os

class KnowledgeExporter:
    @staticmethod
    def to_markdown_faq(qa_pairs: list[dict], title: str = "FAQ") -> str:
        lines = [f"# {title}\n"]
        for i, qa in enumerate(qa_pairs, 1):
            lines.append(f"## {i}. {qa.get('q', '')}\n")
            lines.append(f"{qa.get('a', '')}\n")
            lines.append("---\n")
        return "\n".join(lines)

    @staticmethod
    def to_json(data: dict) -> str:
        return json.dumps(data, ensure_ascii=False, indent=2)

    @staticmethod
    def to_csv(qa_pairs: list[dict]) -> str:
        lines = ["question,answer"]
        for qa in qa_pairs:
            q = qa.get("q", "").replace('"', '""')
            a = qa.get("a", "").replace('"', '""')
            lines.append(f'"{q}","{a}"')
        return "\n".join(lines)

    @staticmethod
    def save(content: str, output_path: str):
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        return output_path
