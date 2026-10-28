
import json
import re
from pathlib import Path


INPUT_FILE = Path(
    "data/regulatory/rbi_kyc_extraction_review.json"
)

OUTPUT_FILE = Path(
    "data/regulatory/rbi_kyc_main_clause_preview.json"
)


def classify_candidate(candidate):
    """Suggest a review category without validating legal meaning."""
    text = candidate["opening_text"].strip()
    page = candidate["source_page"]
    lower_text = text.lower()

    if page == 3:
        return "review_introductory_or_preamble"

    if "deleted" in lower_text or "omitted" in lower_text:
        return "review_deleted_or_omitted_text"

    if re.match(
        r"^\s*(?:\d+\s*)?[\"“‘]",
        text,
    ):
        return "review_possible_definition"

    if re.match(
        r"^(?:definitions|short title and commencement|"
        r"applicability|scope|title)\s*[:.]?$",
        text,
        re.IGNORECASE,
    ):
        return "review_possible_heading"

    if re.match(
        r"^(?:explanation|provided that|"
        r"provided further that|exception|illustration)\b",
        text,
        re.IGNORECASE,
    ):
        return "review_possible_proviso_or_explanation"

    if re.match(
        r"^(?:\([a-z0-9ivx]+\)\s*)+",
        text,
        re.IGNORECASE,
    ):
        return "review_possible_subclause"

    if re.search(
        r"\b(shall|must|required to|is required to|"
        r"are required to|should)\b",
        lower_text,
    ):
        return "review_possible_obligation"

    if text.endswith(":"):
        return "review_possible_heading_or_list_intro"

    return "unclassified_needs_manual_review"


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    data = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    candidates = [
        candidate
        for candidate in data["candidates"]
        if candidate["candidate_type"] == "numbered"
        and 3 <= candidate["source_page"] <= 70
    ]

    for candidate in candidates:
        candidate["review_classification"] = (
            classify_candidate(candidate)
        )
        candidate["review_status"] = (
            "needs_manual_source_verification"
        )

    result = {
        "source_document": data["source_document"],
        "candidate_count": len(candidates),
        "notice": (
            "Preliminary review suggestions only. "
            "Original candidate text is retained. "
            "No candidates have been deleted or legally validated."
        ),
        "candidates": candidates,
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_FILE.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    counts = {}

    for candidate in candidates:
        classification = candidate["review_classification"]
        counts[classification] = (
            counts.get(classification, 0) + 1
        )

    print("Review classifications generated.")
    print(f"Candidates retained: {len(candidates)}")
    print("\nClassification counts:")

    for classification, count in sorted(counts.items()):
        print(f"{classification}: {count}")

    print("\nAll candidates still require manual verification.")
    print(f"Output file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
