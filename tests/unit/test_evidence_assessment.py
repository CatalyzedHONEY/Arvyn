from app.compliance.evidence_assessment import (
    assess_evidence_description,
)


def test_empty_description_is_insufficient_evidence():
    result = assess_evidence_description("   ")
    assert result.status == "insufficient_evidence"
    assert result.automated_legal_decision is False


def test_nonempty_description_requires_manual_review():
    result = assess_evidence_description(
        "Customer identity document reviewed."
    )
    assert result.status == "requires_manual_review"
    assert result.automated_legal_decision is False


def test_manual_review_explanation_mentions_source_document():
    result = assess_evidence_description(
        "Identity document uploaded."
    )
    assert "source document" in result.explanation