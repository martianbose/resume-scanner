from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field


class MedicalStatus(StrEnum):
    FIT = "fit"
    FIT_WITH_RESTRICTIONS = "fit_with_restrictions"
    PENDING = "pending"
    UNFIT = "unfit"
    NOT_APPLICABLE = "not_applicable"

class MedicalEligibility(BaseModel):
    status: MedicalStatus = MedicalStatus.NOT_APPLICABLE
    certificate_id: str | None = None
    issuing_authority: str | None = None
    valid_until: date | None = None
    restrictions: list[str] = Field(default_factory=list)
    attested_by_candidate: bool = False

class ScanRequest(BaseModel):
    resume_text: str = Field(..., min_length=50)
    job_description: str = Field(..., min_length=50)
    must_have_skills: list[str] = Field(default_factory=list)
    require_medical_clearance: bool = False
    medical_eligibility: MedicalEligibility = Field(default_factory=MedicalEligibility)

class ScanResponse(BaseModel):
    overall_score: float
    lexical_score: float
    semantic_score: float
    must_have_coverage: float
    backend: str
    matched_terms: list[str]
    missing_terms: list[str]
    recommendations: list[str]
    eligible_to_proceed: bool
    medical_status: MedicalStatus
    restrictions: list[str]
    expiring_soon: bool
    days_until_expiry: int | None
    eligibility_reasons: list[str]
