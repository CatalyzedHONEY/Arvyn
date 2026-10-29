from dataclasses import dataclass
from typing import Literal


AssessmentStatus = Literal[
    "supported",
    "insufficient_evidence",
    "requires_manual_review",
]


@dataclass(frozen=True)
class EvidenceAssessment:
    status: AssessmentStatus
    explanation: str
    automated_legal_decision: bool = False


def assess_evidence_description(
    evidence_description: str,
) -> EvidenceAssessment:
    """Classify an evidence description for workflow triage only."""
    description = evidence_description.strip()

    if not description:
        return EvidenceAssessment(
            status="insufficient_evidence",
            explanation=(
                "No evidence description was provided. "
                "Next steps: attach or identify the source document, "
                "describe the evidence, and submit it for review."
            ),
        )

    return EvidenceAssessment(
        status="requires_manual_review",
        explanation=(
            "A description alone cannot verify the underlying evidence. "
            "Next steps: inspect the source document, verify its "
            "authenticity and relevance, and compare its contents "
            "with the applicable requirement. Record the reviewer's "
            "findings before deciding the compliance outcome."
        ),
    )