from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def digest_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class AuditLogger:
    def __init__(self, log_path: str | Path = "logs/scans.jsonl") -> None:
        self.log_path = Path(log_path)

    def log_scan(
        self,
        *,
        resume_text: str,
        job_description: str,
        result: dict[str, Any],
        backend: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "resume_sha256_16": digest_text(resume_text),
            "jd_sha256_16": digest_text(job_description),
            "backend": backend,
            "overall_score": result["overall_score"],
            "lexical_score": result["lexical_score"],
            "semantic_score": result["semantic_score"],
            "must_have_coverage": result["must_have_coverage"],
            "missing_count": len(result.get("missing_terms", [])),
            "metadata": metadata or {},
        }
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        return record
