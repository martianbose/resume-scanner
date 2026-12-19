# Resume Scanner

Hybrid lexical (TF-IDF) + semantic resume-to-JD scanner with PDF/DOCX/TXT parsing, alias normalization, SHA-256 JSONL audit logging, and a decoupled medical-eligibility gate.

> Note: Similarity scores are decision-support heuristics; medical eligibility fields are administrative clearance gates, not clinical diagnoses.

## Quickstart
```bash
pip install -e ".[dev]"
ruff check app tests
pytest -q
uvicorn app.main:app --reload --port 8000
```
