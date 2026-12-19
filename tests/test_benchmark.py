from __future__ import annotations

import json

import app.scorer as scorer_mod
from app.audit import AuditLogger
from app.parser import extract_text_from_bytes, split_into_sections
from app.scorer import score_resume_against_jd

BENCHMARK_PAIRS = [
    (
        "ml_strong",
        "Python, PyTorch, scikit-learn, FastAPI, Docker, PostgreSQL. Built ML pipelines.",
        "Senior ML Engineer needing Python, PyTorch, sklearn, Docker, postgres, FastAPI.",
        ["python", "pytorch", "postgresql"],
    ),
    (
        "ml_partial",
        "Python, pandas, SQL, basic scikit-learn notebooks. Academic projects.",
        "Senior ML Engineer needing Python, PyTorch, sklearn, Docker, postgres, FastAPI.",
        ["python", "pytorch", "postgresql"],
    ),
    (
        "ml_mismatch",
        "Wedding photography, Lightroom, client booking, studio lighting, invoicing.",
        "Senior ML Engineer needing Python, PyTorch, sklearn, Docker, postgres, FastAPI.",
        ["python", "pytorch", "postgresql"],
    ),
    (
        "data_strong",
        "SQL, dbt, Spark, Airflow, Kubernetes, snowflake warehousing and CI/CD.",
        "Data Platform Engineer: SQL, dbt, Spark, k8s, Airflow, CI/CD pipelines.",
        ["sql", "dbt", "kubernetes"],
    ),
    (
        "data_partial",
        "SQL, Python ETL scripts, Tableau dashboards, relational modeling.",
        "Data Platform Engineer: SQL, dbt, Spark, k8s, Airflow, CI/CD pipelines.",
        ["sql", "dbt", "kubernetes"],
    ),
    (
        "data_mismatch",
        "Retail store manager, inventory counts, POS cash handling, shift scheduling.",
        "Data Platform Engineer: SQL, dbt, Spark, k8s, Airflow, CI/CD pipelines.",
        ["sql", "dbt", "kubernetes"],
    ),
]


def test_benchmark_score_ordering_per_domain() -> None:
    scores = {}
    for name, resume, jd, must_have in BENCHMARK_PAIRS:
        res = score_resume_against_jd(resume, jd, must_have, enable_embeddings=False)
        scores[name] = res["overall_score"]

    assert scores["ml_strong"] > scores["ml_partial"] > scores["ml_mismatch"]
    assert scores["data_strong"] > scores["data_partial"] > scores["data_mismatch"]


def test_alias_normalization_prevents_false_gaps() -> None:
    res = score_resume_against_jd(
        "Experience with sklearn, postgres, and k8s in production.",
        "Looking for scikit-learn, postgresql, and kubernetes.",
        ["scikit-learn", "postgresql", "kubernetes"],
        enable_embeddings=False,
    )
    assert res["must_have_coverage"] == 100.0
    assert "scikit-learn" not in res["missing_terms"]
    assert "postgresql" not in res["missing_terms"]
    assert "kubernetes" not in res["missing_terms"]


def test_section_splitting_and_audit_logging(tmp_path) -> None:
    sample = (
        b"Jane Doe\n"
        b"Skills\nPython, FastAPI\n"
        b"Experience\nBackend Engineer at Acme\n"
    )
    extracted = extract_text_from_bytes(sample, "resume.txt")
    sections = split_into_sections(extracted)
    assert "skills" in sections
    assert "experience" in sections

    result = score_resume_against_jd(extracted, "Python FastAPI engineer", enable_embeddings=False)
    logger = AuditLogger(tmp_path / "scans.jsonl")
    record = logger.log_scan(
        resume_text=extracted,
        job_description="Python FastAPI engineer",
        result=result,
        backend=result["backend"],
    )

    lines = (tmp_path / "scans.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    loaded = json.loads(lines[0])
    assert loaded["resume_sha256_16"] == record["resume_sha256_16"]


def test_tfidf_fallback_when_embedding_model_is_none(monkeypatch) -> None:
    scorer_mod._load_embedding_model.cache_clear()
    monkeypatch.setattr(scorer_mod, "_load_embedding_model", lambda _name="all-MiniLM-L6-v2": None)

    result = score_resume_against_jd(
        "Python engineer with FastAPI and Docker.",
        "Looking for Python and FastAPI engineer.",
        ["python", "fastapi"],
        enable_embeddings=True,
    )
    assert result["backend"] == "tfidf-fallback"
    assert result["semantic_score"] == result["lexical_score"]
    scorer_mod._load_embedding_model.cache_clear()


def test_must_have_word_boundary_avoids_false_positives() -> None:
    result = score_resume_against_jd(
        "Built NoSQL stores and Docker containers.",
        "Backend role.",
        ["sql", "docker"],
        enable_embeddings=False,
    )
    assert result["must_have_coverage"] == 50.0
