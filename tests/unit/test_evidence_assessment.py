
from app.compliance.evidence_assessment import (
    assess_evidence_description,
    suggest_requirement_matches,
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


def test_matching_ranks_requirement_with_more_shared_words():
    requirements = [
        {
            "id": 1,
            "requirement_identifier": "REQ-1",
            "original_text": (
                "Maintain customer identity verification records"
            ),
        },
        {
            "id": 2,
            "requirement_identifier": "REQ-2",
            "original_text": "Document office cleaning schedules",
        },
    ]

    results = suggest_requirement_matches(
        "Customer identity verification records maintained",
        requirements,
    )

    assert results
    assert results[0].requirement_id == 1
    assert results[0].review_required is True


def test_matching_returns_no_results_for_empty_description():
    requirements = [
        {
            "id": 1,
            "requirement_identifier": "REQ-1",
            "original_text": "Verify customer identity",
        }
    ]

    results = suggest_requirement_matches("   ", requirements)

    assert results == []


def test_matching_respects_result_limit():
    requirements = [
        {
            "id": index,
            "requirement_identifier": f"REQ-{index}",
            "original_text": (
                f"Customer identity verification record {index}"
            ),
        }
        for index in range(1, 4)
    ]

    results = suggest_requirement_matches(
        "Customer identity verification records",
        requirements,
        limit=2,
    )

    assert len(results) == 2


def test_matching_ignores_common_words():
    requirements = [
        {
            "id": 1,
            "requirement_identifier": "REQ-1",
            "original_text": (
                "The institution must verify customer identity "
                "using an official document."
            ),
        },
        {
            "id": 2,
            "requirement_identifier": "REQ-2",
            "original_text": (
                "The institution shall maintain records and "
                "ensure that records are reviewed."
            ),
        },
    ]

    results = suggest_requirement_matches(
        "Verify customer identity using an official document",
        requirements,
    )

    assert results
    assert results[0].requirement_id == 1
    assert results[0].score > 0


def test_identity_verification_ranks_above_acceptance_policy():
    requirements = [
        {
            "id": 1,
            "requirement_identifier": "REQ-IDENTITY",
            "original_text": (
                "Verify customer identity using official identity documents"
            ),
        },
        {
            "id": 2,
            "requirement_identifier": "REQ-ACCEPTANCE",
            "original_text": (
                "Frame a customer acceptance policy for onboarding"
            ),
        },
    ]

    results = suggest_requirement_matches(
        "Customer identity verification using official identity documents",
        requirements,
    )

    assert results
    assert results[0].requirement_id == 1
