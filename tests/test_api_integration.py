import json

from fastapi.testclient import TestClient

from app.audit import AuditLogger
from app.main import app, get_audit_logger

SAMPLE_RESUME = (
    "Alex Rivera\nSkills\nPython, FastAPI, Docker, PostgreSQL\nExperience\nBackend Engineer."
)
SAMPLE_JD = "Looking for Python, FastAPI, and PostgreSQL engineer."


def test_scan_and_scan_file(tmp_path):
    log_path = tmp_path / "audit.jsonl"
    app.dependency_overrides[get_audit_logger] = lambda: AuditLogger(log_path)
    try:
        client = TestClient(app)
        r = client.post(
            "/scan",
            json={
                "resume_text": SAMPLE_RESUME,
                "job_description": SAMPLE_JD,
                "must_have_skills": ["python"],
                "require_medical_clearance": True,
                "medical_eligibility": {
                    "status": "fit_with_restrictions",
                    "valid_until": "2028-12-31",
                    "restrictions": ["Daylight shifts only"],
                    "attested_by_candidate": True,
                },
            },
        )
        assert r.status_code == 200 and r.json()["eligible_to_proceed"] is True
        bad = client.post(
            "/scan-file",
            files={"file": ("bad.exe", b"MZ", "application/octet-stream")},
            data={"job_description": SAMPLE_JD},
        )
        assert bad.status_code == 400
        logged = json.loads(log_path.read_text(encoding="utf-8").splitlines()[0])
        assert len(logged["resume_sha256_16"]) == 16
    finally:
        app.dependency_overrides.pop(get_audit_logger, None)
