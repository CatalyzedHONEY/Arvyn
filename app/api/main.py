import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.compliance.evidence_assessment import (
    assess_evidence_description,
    suggest_requirement_matches,
)
from app.core.config import settings
from app.db.models import (
    ComplianceCheck,
    HumanReview,
    RegulatoryRequirement,
)
from app.db.session import SessionLocal


SUMMARY_FILE = Path(
    "data/regulatory/rbi_kyc_footnote_validation_summary.json"
)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Evidence-driven regulatory compliance auditing platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class ComplianceCheckRequest(BaseModel):
    requirement_id: int
    evidence_description: str
    assessment_status: Literal[
        "pending",
        "supported",
        "insufficient_evidence",
        "requires_manual_review",
    ] = "pending"
    assessment_notes: str | None = None


class EvidenceAssessmentRequest(BaseModel):
    assessment_notes: str

class HumanReviewRequest(BaseModel):
    decision: Literal[
        "supported",
        "not_supported",
        "additional_evidence_required",
    ]

    reviewer_name: str = Field(min_length=1, max_length=200)

    reviewer_notes: str = Field(min_length=1, max_length=5000)

class RequirementMatchRequest(BaseModel):
    evidence_description: str = Field(
        min_length=1,
        max_length=5000,
        description=(
            "Description of the evidence to match against "
            "regulatory requirements."
        ),
    )


@app.get("/")
def root():
    return {
        "message": "Welcome to CompliGraph!",
        "version": settings.app_version,
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
    }


@app.get("/footnotes/summary")
def footnote_validation_summary():
    if not SUMMARY_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail="Footnote validation summary not found.",
        )

    try:
        return json.loads(
            SUMMARY_FILE.read_text(encoding="utf-8")
        )
    except (json.JSONDecodeError, OSError):
        raise HTTPException(
            status_code=500,
            detail="Unable to read the footnote validation summary.",
        )


@app.get("/requirements")
def list_requirements():
    session = SessionLocal()

    try:
        requirements = session.scalars(
            select(RegulatoryRequirement)
            .where(
                RegulatoryRequirement.requirement_identifier.like(
                    "RBI-KYC-MD-2016-%"
                )
            )
            .order_by(RegulatoryRequirement.id)
        ).all()

        return {
            "count": len(requirements),
            "validation_status": "unverified_candidates",
            "requirements": [
                {
                    "id": item.id,
                    "requirement_identifier": (
                        item.requirement_identifier
                    ),
                    "clause_reference": item.clause_reference,
                    "source_page": item.source_page,
                    "source_line": item.source_line,
                    "original_text": item.original_text,
                    "category": item.category,
                }
                for item in requirements
            ],
        }

    finally:
        session.close()


@app.post("/compliance-checks")
def create_compliance_check(request: ComplianceCheckRequest):
    session = SessionLocal()

    try:
        requirement = session.get(
            RegulatoryRequirement,
            request.requirement_id,
        )

        if requirement is None:
            raise HTTPException(
                status_code=404,
                detail="Regulatory requirement not found.",
            )

        check = ComplianceCheck(
            requirement_id=request.requirement_id,
            evidence_description=request.evidence_description,
            assessment_status=request.assessment_status,
            assessment_notes=request.assessment_notes,
        )

        session.add(check)
        session.commit()
        session.refresh(check)

        return {
            "message": "Compliance check recorded.",
            "id": check.id,
            "requirement_id": check.requirement_id,
            "assessment_status": check.assessment_status,
            "created_at": check.created_at,
        }

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


@app.get("/compliance-checks")
def list_compliance_checks():
    session = SessionLocal()

    try:
        checks = session.scalars(
            select(ComplianceCheck).order_by(
                ComplianceCheck.id
            )
        ).all()

        return {
            "count": len(checks),
            "compliance_checks": [
                {
                    "id": check.id,
                    "requirement_id": check.requirement_id,
                    "requirement_identifier": (
                        check.requirement.requirement_identifier
                        if check.requirement
                        else None
                    ),
                    "requirement_text": (
                        check.requirement.original_text
                        if check.requirement
                        else None
                    ),
                    "requirement_clause": (
                        check.requirement.clause_reference
                        if check.requirement
                        else None
                    ),
                    "requirement_source_page": (
                        check.requirement.source_page
                        if check.requirement
                        else None
                    ),
                    "evidence_description": (
                        check.evidence_description
                    ),
                    "assessment_status": check.assessment_status,
                    "assessment_notes": check.assessment_notes,
                    "created_at": check.created_at,
                }
                for check in checks
            ],
        }

    finally:
        session.close()


@app.get("/requirements/{requirement_id}")
def get_requirement_detail(requirement_id: int):
    session = SessionLocal()

    try:
        requirement = session.get(
            RegulatoryRequirement,
            requirement_id,
        )

        if requirement is None:
            raise HTTPException(
                status_code=404,
                detail="Regulatory requirement not found.",
            )

        checks = session.scalars(
            select(ComplianceCheck)
            .where(
                ComplianceCheck.requirement_id == requirement_id
            )
            .order_by(ComplianceCheck.id)
        ).all()

        return {
            "requirement": {
                "id": requirement.id,
                "requirement_identifier": (
                    requirement.requirement_identifier
                ),
                "clause_reference": requirement.clause_reference,
                "source_page": requirement.source_page,
                "source_line": requirement.source_line,
                "original_text": requirement.original_text,
                "category": requirement.category,
                "validation_status": "unverified_candidate",
            },
            "compliance_checks_count": len(checks),
            "compliance_checks": [
                {
                    "id": check.id,
                    "evidence_description": (
                        check.evidence_description
                    ),
                    "assessment_status": check.assessment_status,
                    "assessment_notes": check.assessment_notes,
                    "created_at": check.created_at,
                }
                for check in checks
            ],
        }

    finally:
        session.close()


@app.post("/compliance-checks/{check_id}/assess")
def assess_compliance_check(
    check_id: int,
    request: EvidenceAssessmentRequest,
):
    session = SessionLocal()

    try:
        check = session.get(ComplianceCheck, check_id)

        if check is None:
            raise HTTPException(
                status_code=404,
                detail="Compliance check not found.",
            )

        assessment = assess_evidence_description(
            check.evidence_description
        )

        check.assessment_status = assessment.status
        check.assessment_notes = (
            f"{assessment.explanation}\n"
            f"Reviewer notes: {request.assessment_notes}"
        )

        session.commit()
        session.refresh(check)

        return {
            "message": "Assessment recorded for human review.",
            "id": check.id,
            "requirement_id": check.requirement_id,
            "evidence_description": check.evidence_description,
            "assessment_status": check.assessment_status,
            "assessment_notes": check.assessment_notes,
            "created_at": check.created_at,
            "automated_legal_decision": (
                assessment.automated_legal_decision
            ),
        }

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


@app.post("/requirements/match")
def match_requirements(request: RequirementMatchRequest):
    evidence_description = request.evidence_description.strip()

    if not evidence_description:
        raise HTTPException(
            status_code=422,
            detail=(
                "Evidence description must not be empty "
                "or whitespace only."
            ),
        )

    session = SessionLocal()

    try:
        requirements = session.scalars(
            select(RegulatoryRequirement).order_by(
                RegulatoryRequirement.id
            )
        ).all()

        candidates = [
            {
                "id": item.id,
                "requirement_identifier": item.requirement_identifier,
                "original_text": item.original_text,
            }
            for item in requirements
        ]

        matches = suggest_requirement_matches(
            evidence_description=evidence_description,
            requirements=candidates,
        )

        return {
            "message": "Candidate matches for human review only.",
            "automated_legal_decision": False,
            "count": len(matches),
            "matches": [
                {
                    "requirement_id": match.requirement_id,
                    "requirement_identifier": (
                        match.requirement_identifier
                    ),
                    "requirement_text": match.requirement_text,
                    "similarity_score": match.score,
                    "review_required": match.review_required,
                }
                for match in matches
            ],
        }

    finally:
        session.close()


@app.post("/compliance-checks/{check_id}/human-review")
def create_human_review(
    check_id: int,
    request: HumanReviewRequest,
):
    session = SessionLocal()

    try:
        check = session.get(ComplianceCheck, check_id)

        if check is None:
            raise HTTPException(
                status_code=404,
                detail="Compliance check not found.",
            )

        review = HumanReview(
            compliance_check_id=check_id,
            decision=request.decision,
            reviewer_name=request.reviewer_name.strip(),
            reviewer_notes=request.reviewer_notes.strip(),
        )

        if not review.reviewer_name or not review.reviewer_notes:
            raise HTTPException(
                status_code=422,
                detail="Reviewer name and notes cannot be blank.",
            )

        session.add(review)

        status_by_decision = {
            "supported": "supported",
            "not_supported": "insufficient_evidence",
            "additional_evidence_required": "requires_manual_review",
        }

        check.assessment_status = status_by_decision[request.decision]

        session.commit()
        session.refresh(review)

        return {
            "message": "Human review recorded successfully.",
            "id": review.id,
            "compliance_check_id": review.compliance_check_id,
            "decision": review.decision,
            "reviewer_name": review.reviewer_name,
            "reviewer_notes": review.reviewer_notes,
            "created_at": review.created_at,
        }

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


@app.get("/compliance-checks/{check_id}/human-reviews")
def list_human_reviews(check_id: int):
    session = SessionLocal()

    try:
        check = session.get(ComplianceCheck, check_id)

        if check is None:
            raise HTTPException(
                status_code=404,
                detail="Compliance check not found.",
            )

        reviews = session.scalars(
            select(HumanReview)
            .where(HumanReview.compliance_check_id == check_id)
            .order_by(HumanReview.created_at.desc(), HumanReview.id.desc())
        ).all()

        return {
            "compliance_check_id": check_id,
            "count": len(reviews),
            "human_reviews": [
                {
                    "id": review.id,
                    "decision": review.decision,
                    "reviewer_name": review.reviewer_name,
                    "reviewer_notes": review.reviewer_notes,
                    "created_at": review.created_at,
                }
                for review in reviews
            ],
        }

    finally:
        session.close()
