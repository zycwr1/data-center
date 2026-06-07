"""多格式文档加载器 — PDF/Word/Excel/Markdown/TXT"""
import asyncio, logging
from pathlib import Path

logger = logging.getLogger(__name__)
SUPPORTED = {".pdf", ".docx", ".xlsx", ".md", ".txt", ".markdown"}

class DocumentLoader:
    @staticmethod
    def supports(path: str) -> bool:
        return Path(path).suffix.lower() in SUPPORTED

    async def load(self, path: str) -> dict:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(path)
        ext = p.suffix.lower()
        logger.info(f"Loading: {p.name}")
        if ext == ".pdf":      text = await self._load_pdf(path)
        elif ext == ".docx":   text = await self._load_docx(path)
        elif ext == ".xlsx":   text = await self._load_xlsx(path)
        else:                  text = await self._load_text(path)
        return {"path": str(p), "name": p.name, "type": ext, "text": text, "size": len(text)}

    async def _load_text(self, path: str) -> str:
        def _r():
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        return await asyncio.to_thread(_r)

    async def _load_pdf(self, path: str) -> str:
        def _r():
            from PyPDF2 import PdfReader
            return "\n\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
        return await asyncio.to_thread(_r)

    async def _load_docx(self, path: str) -> str:
        def _r():
            from docx import Document
            return "\n\n".join(p.text for p in Document(path).paragraphs if p.text.strip())
        return await asyncio.to_thread(_r)

    async def _load_xlsx(self, path: str) -> str:
        def _r():
            import openpyxl
            wb = openpyxl.load_workbook(path, data_only=True)
            rows = []
            for sheet in wb.worksheets:
                rows.append(f"# {sheet.title}")
                for row in sheet.iter_rows(values_only=True):
                    rows.append("\t".join(str(c) if c is not None else "" for c in row))
            return "\n".join(rows)
        return await asyncio.to_thread(_r)

loader = DocumentLoader()
