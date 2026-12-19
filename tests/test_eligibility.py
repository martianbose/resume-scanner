from datetime import date

from app.eligibility import evaluate_medical_eligibility
from app.schemas import MedicalEligibility, MedicalStatus


def test_fit_with_restrictions_requires_docs():
    d = evaluate_medical_eligibility(
        MedicalEligibility(
            status=MedicalStatus.FIT_WITH_RESTRICTIONS,
            valid_until=date(2027, 6, 1),
            attested_by_candidate=True,
        ),
        require_clearance=True,
        as_of=date(2026, 12, 19),
    )
    assert not d.eligible_to_proceed


def test_expiry_boundaries():
    exp = date(2026, 12, 19)
    assert evaluate_medical_eligibility(
        MedicalEligibility(status=MedicalStatus.FIT, valid_until=exp, attested_by_candidate=True),
        require_clearance=True,
        as_of=exp,
    ).eligible_to_proceed
    assert not evaluate_medical_eligibility(
        MedicalEligibility(status=MedicalStatus.FIT, valid_until=exp, attested_by_candidate=True),
        require_clearance=True,
        as_of=date(2026, 12, 20),
    ).eligible_to_proceed
