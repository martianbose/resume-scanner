from __future__ import annotations

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile

from app.audit import AuditLogger
from app.eligibility import evaluate_medical_eligibility
from app.parser import extract_text_from_bytes, split_into_sections
from app.schemas import MedicalEligibility, ScanRequest, ScanResponse
from app.scorer import score_resume_against_jd

app = FastAPI(title="Resume Scanner API", version="0.3.0")
_audit_logger = AuditLogger()


def get_audit_logger() -> AuditLogger:
    return _audit_logger


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/scan", response_model=ScanResponse)
def scan(
    payload: ScanRequest,
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> ScanResponse:
    result = score_resume_against_jd(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        must_have_skills=payload.must_have_skills,
    )
    decision = evaluate_medical_eligibility(
        payload.medical_eligibility,
        require_clearance=payload.require_medical_clearance,
    )
    audit_logger.log_scan(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        result=result,
        backend=result["backend"],
        metadata={
            "endpoint": "/scan",
            "eligible_to_proceed": decision.eligible_to_proceed,
            "medical_status": decision.medical_status.value,
            "expiring_soon": decision.expiring_soon,
        },
    )
    return ScanResponse(
        **result,
        eligible_to_proceed=decision.eligible_to_proceed,
        medical_status=decision.medical_status,
        restrictions=decision.restrictions,
        expiring_soon=decision.expiring_soon,
        days_until_expiry=decision.days_until_expiry,
        eligibility_reasons=decision.reasons,
    )


@app.post("/scan-file")
async def scan_file(
    file: UploadFile = File(...),
    job_description: str = Form(...),
    must_have_skills: str = Form(""),
    audit_logger: AuditLogger = Depends(get_audit_logger),
) -> dict:
    raw = await file.read()
    filename = file.filename or "resume.txt"
    try:
        resume_text = extract_text_from_bytes(raw, filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    sections = split_into_sections(resume_text)
    skills = [s.strip() for s in must_have_skills.split(",") if s.strip()]
    result = score_resume_against_jd(
        resume_text=resume_text,
        job_description=job_description,
        must_have_skills=skills,
    )
    decision = evaluate_medical_eligibility(MedicalEligibility(), require_clearance=False)
    rec = audit_logger.log_scan(
        resume_text=resume_text,
        job_description=job_description,
        result=result,
        backend=result["backend"],
        metadata={
            "endpoint": "/scan-file",
            "filename": filename,
            "sections": sorted(sections),
        },
    )
    return {
        "filename": filename,
        "sections_detected": sorted(sections),
        "audit_sha256_16": rec["resume_sha256_16"],
        "eligible_to_proceed": decision.eligible_to_proceed,
        "medical_status": decision.medical_status.value,
        **result,
    }
