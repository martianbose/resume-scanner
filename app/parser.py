from __future__ import annotations

import io
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader

SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "summary": re.compile(r"^(summary|profile|objective|about)\b", re.I),
    "skills": re.compile(r"^(skills|technical skills|core competencies|stack)\b", re.I),
    "experience": re.compile(r"^(experience|work experience|employment|history)\b", re.I),
    "projects": re.compile(r"^(projects|selected projects|research)\b", re.I),
    "education": re.compile(r"^(education|academic background|qualifications)\b", re.I),
}


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_text_from_bytes(data: bytes, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        return normalize_text("\n".join(p.extract_text() or "" for p in reader.pages))
    if ext == ".docx":
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                if row_text:
                    parts.append(row_text)
        return normalize_text("\n".join(parts))
    if ext in {".txt", ".md", ""}:
        return normalize_text(data.decode("utf-8", errors="replace"))
    raise ValueError(f"Unsupported file format: {ext or 'unknown'}")


def split_into_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw in normalize_text(text).splitlines():
        line = raw.strip()
        if not line:
            continue
        cleaned = re.sub(r"[:\-–—|#]+$", "", line).strip()
        matched = next(
            (
                k
                for k, pat in SECTION_PATTERNS.items()
                if len(cleaned) <= 45 and len(cleaned.split()) <= 5 and pat.match(cleaned)
            ),
            None,
        )
        if matched:
            current = matched
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items() if v}
