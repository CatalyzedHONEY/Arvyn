
import json
from pathlib import Path


INPUT_FILE = Path(
    "data/regulatory/rbi_kyc_extraction_review.json"
)

OUTPUT_FILE = Path(
    "data/regulatory/rbi_kyc_main_clause_preview.json"
)


def classify_candidate(candidate):
    text = candidate["opening_text"].strip()
    page = candidate["source_page"]

    if page == 3:
        return "review_introductory_or_preamble"

    if text.lstrip("0123456789 ").startswith(("“", '"')):
        return "review_possible_nested_definition"

    if "deleted" in text.lower():
        return "review_deleted_clause"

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

    result = {
        "source_document": data["source_document"],
        "candidate_count": len(candidates),
        "notice": (
            "Preliminary classifications only. "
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

    print(f"\nOutput file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
