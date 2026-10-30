from collections import Counter
from dataclasses import dataclass
import math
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


_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being",
    "by", "for", "from", "has", "have", "in", "into", "is", "it",
    "its", "of", "on", "or", "our", "shall", "should", "the",
    "their", "this", "those", "to", "was", "were", "which", "with",
    "must", "may", "where", "when", "who", "will", "would",
    "ensure", "ensuring", "maintain", "maintained",
    "provide", "provided", "including",
}


def _normalise_word(word: str) -> str:
    """Apply lightweight stemming without external dependencies."""
    if len(word) > 5 and word.endswith("ies"):
        return word[:-3] + "y"

    if len(word) > 5 and word.endswith("ing"):
        word = word[:-3]
        if len(word) > 2 and word[-1] == word[-2]:
            word = word[:-1]
        return word

    if len(word) > 4 and word.endswith("ed"):
        word = word[:-2]
        if len(word) > 2 and word[-1] == word[-2]:
            word = word[:-1]
        return word

    if len(word) > 4 and word.endswith("es"):
        return word[:-2]

    if len(word) > 3 and word.endswith("s"):
        return word[:-1]

    return word


def _normalise_text(text: str) -> set[str]:
    """Extract meaningful, normalized words for candidate matching."""
    words = re.findall(r"\b[a-z0-9]+\b", text.lower())

    return {
        normalized
        for word in words
        if len(word) > 1
        and word not in _STOP_WORDS
        for normalized in [_normalise_word(word)]
        if len(normalized) > 1
    }


def _tokenize(text: str) -> list[str]:
    """Preserve token order for phrase matching."""
    words = re.findall(r"\b[a-z0-9]+\b", text.lower())

    return [
        normalized
        for word in words
        if len(word) > 1 and word not in _STOP_WORDS
        for normalized in [_normalise_word(word)]
        if len(normalized) > 1
    ]


def _idf_weights(
    documents: list[set[str]],
) -> dict[str, float]:
    """Give rarer terms more weight than common terms."""
    document_frequency = Counter(
        word
        for document in documents
        for word in document
    )

    total_documents = len(documents)

    return {
        word: math.log(
            1 + (total_documents - frequency + 0.5)
            / (frequency + 0.5)
        )
        for word, frequency in document_frequency.items()
    }


def suggest_requirement_matches(
    evidence_description: str,
    requirements: list[dict],
    limit: int = 5,
) -> list[RequirementMatch]:
    """
    Rank potential requirement candidates for human review.

    Scores are retrieval signals, not probabilities or compliance decisions.
    """
    if limit <= 0 or not evidence_description.strip():
        return []

    evidence_tokens = _tokenize(evidence_description)
    evidence_words = set(evidence_tokens)

    if not evidence_words:
        return []

    prepared_requirements = []

    for requirement in requirements:
        requirement_text = str(
            requirement.get("original_text") or ""
        )
        requirement_words = _normalise_text(requirement_text)

        if not requirement_words:
            continue

        try:
            requirement_id = int(requirement["id"])
        except (KeyError, TypeError, ValueError):
            continue

        prepared_requirements.append(
            {
                "id": requirement_id,
                "identifier": str(
                    requirement.get("requirement_identifier") or ""
                ),
                "text": requirement_text,
                "words": requirement_words,
                "tokens": _tokenize(requirement_text),
            }
        )

    if not prepared_requirements:
        return []

    idf = _idf_weights(
        [item["words"] for item in prepared_requirements]
    )

    evidence_weight = sum(
        idf.get(word, 0.0) for word in evidence_words
    )

    if evidence_weight <= 0:
        return []

    evidence_bigrams = set(
        zip(evidence_tokens, evidence_tokens[1:])
    )

    matches = []

    for item in prepared_requirements:
        requirement_words = item["words"]
        overlap = evidence_words & requirement_words

        if not overlap:
            continue

        shared_weight = sum(
            idf.get(word, 0.0) for word in overlap
        )

        # How much of the evidence's meaningful vocabulary is covered?
        evidence_coverage = shared_weight / evidence_weight

        # Weighted Jaccard reduces the impact of generic shared terms.
        union = evidence_words | requirement_words
        union_weight = sum(
            idf.get(word, 0.0) for word in union
        )

        weighted_jaccard = (
            shared_weight / union_weight
            if union_weight > 0
            else 0.0
        )

        # Reward matching multi-word phrases where available.
        requirement_bigrams = set(
            zip(item["tokens"], item["tokens"][1:])
        )

        phrase_score = (
            len(evidence_bigrams & requirement_bigrams)
            / len(evidence_bigrams)
            if evidence_bigrams
            else 0.0
        )

        score = (
            0.65 * evidence_coverage
            + 0.25 * weighted_jaccard
            + 0.10 * phrase_score
        )

        matches.append(
            RequirementMatch(
                requirement_id=item["id"],
                requirement_identifier=item["identifier"],
                requirement_text=item["text"],
                score=round(min(score, 1.0), 4),
                review_required=True,
            )
        )

    return sorted(
        matches,
        key=lambda match: (
            -match.score,
            match.requirement_id,
        ),
    )[:limit]