
from fastapi.testclient import TestClient

from app.api.main import app


client = TestClient(app)


def test_requirement_detail_returns_linked_checks():
    response = client.get("/requirements/1")

    assert response.status_code == 200

    data = response.json()

    assert data["requirement"]["id"] == 1
    assert data["requirement"]["validation_status"] == (
        "unverified_candidate"
    )
    assert data["compliance_checks_count"] == len(
        data["compliance_checks"]
    )


def test_missing_requirement_returns_404():
    response = client.get("/requirements/999999")

    assert response.status_code == 404


def test_invalid_assessment_status_is_rejected():
    response = client.post(
        "/compliance-checks",
        json={
            "requirement_id": 1,
            "evidence_description": "Test evidence",
            "assessment_status": "compliant",
        },
    )

    assert response.status_code == 422


def test_missing_compliance_check_returns_404():
    response = client.post(
        "/compliance-checks/999999/assess",
        json={
            "assessment_status": "requires_manual_review",
            "assessment_notes": "Test missing check.",
        },
    )

    assert response.status_code == 404

def test_assessment_requires_manual_review_for_described_evidence():
    create_response = client.post(
        "/compliance-checks",
        json={
            "requirement_id": 1,
            "evidence_description": "Testing evidence with a brief description.",
        },
    )

    assert create_response.status_code == 200
    check_id = create_response.json()["id"]

    response = client.post(
        f"/compliance-checks/{check_id}/assess",
        json={
            "assessment_notes": "Testing assessment integration.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["assessment_status"] == "requires_manual_review"
    assert data["automated_legal_decision"] is False
    assert "source document" in data["assessment_notes"]