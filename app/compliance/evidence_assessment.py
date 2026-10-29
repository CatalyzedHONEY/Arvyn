from dataclasses import dataclass
import re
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


@dataclass(frozen=True)
class RequirementMatch:
    requirement_id: int
    requirement_identifier: str
    requirement_text: str
    score: float
    review_required: bool = True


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


def _normalise_text(text: str) -> set[str]:
    """Extract simple, normalised words for candidate matching."""
    return {
        word
        for word in re.findall(r"\b[a-z0-9]+\b", text.lower())
        if len(word) > 1
    }


def suggest_requirement_matches(
    evidence_description: str,
    requirements: list[dict],
    limit: int = 5,
) -> list[RequirementMatch]:
    """Rank possible requirement matches; never determine compliance."""
    evidence_words = _normalise_text(evidence_description)

    if not evidence_words or limit <= 0:
        return []

    matches = []

    for requirement in requirements:
        requirement_text = str(requirement.get("original_text") or "")
        requirement_words = _normalise_text(requirement_text)

        if not requirement_words:
            continue

        overlap = evidence_words & requirement_words
        score = len(overlap) / len(evidence_words | requirement_words)

        if score <= 0:
            continue

        matches.append(
            RequirementMatch(
                requirement_id=int(requirement["id"]),
                requirement_identifier=str(
                    requirement.get("requirement_identifier") or ""
                ),
                requirement_text=requirement_text,
                score=round(score, 4),
            )
        )

    return sorted(
        matches,
        key=lambda match: (
            -match.score,
            match.requirement_id,
        ),
    )[:limit]