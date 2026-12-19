from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from app.schemas import MedicalEligibility, MedicalStatus

DEFAULT_EXPIRY_WARN_DAYS = 30


@dataclass(frozen=True)
class EligibilityDecision:
    eligible_to_proceed: bool
    medical_status: MedicalStatus
    restrictions: list[str] = field(default_factory=list)
    expiring_soon: bool = False
    days_until_expiry: int | None = None
    reasons: list[str] = field(default_factory=list)


def evaluate_medical_eligibility(
    eligibility: MedicalEligibility,
    *,
    require_clearance: bool,
    as_of: date | None = None,
    warn_within_days: int = DEFAULT_EXPIRY_WARN_DAYS,
) -> EligibilityDecision:
    today = as_of or date.today()
    restrictions = list(eligibility.restrictions)
    days_until_expiry = (
        (eligibility.valid_until - today).days if eligibility.valid_until else None
    )
    expiring_soon = bool(
        days_until_expiry is not None and 0 <= days_until_expiry <= warn_within_days
    )
    if not require_clearance:
        return EligibilityDecision(
            True, eligibility.status, restrictions, expiring_soon, days_until_expiry, []
        )
    reasons: list[str] = []
    if eligibility.status not in {MedicalStatus.FIT, MedicalStatus.FIT_WITH_RESTRICTIONS}:
        reasons.append(
            f"Medical status '{eligibility.status.value}' does not satisfy clearance requirement."
        )
    if eligibility.status == MedicalStatus.FIT_WITH_RESTRICTIONS and not restrictions:
        reasons.append("FIT_WITH_RESTRICTIONS requires at least one documented restriction.")
    if eligibility.valid_until is None:
        reasons.append("Missing medical fitness expiration date.")
    elif days_until_expiry is not None and days_until_expiry < 0:
        reasons.append(
            f"Medical fitness certificate expired on {eligibility.valid_until.isoformat()}."
        )
    if not eligibility.attested_by_candidate:
        reasons.append("Candidate attestation for medical eligibility is missing.")
    return EligibilityDecision(
        len(reasons) == 0,
        eligibility.status,
        restrictions,
        expiring_soon,
        days_until_expiry,
        reasons,
    )
