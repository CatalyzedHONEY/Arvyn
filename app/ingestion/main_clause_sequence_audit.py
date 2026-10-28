
import json
from pathlib import Path


INPUT_FILE = Path(
    "data/regulatory/rbi_kyc_main_clause_preview.json"
)

OUTPUT_FILE = Path(
    "data/regulatory/rbi_kyc_main_clause_sequence_audit.json"
)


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
        if candidate["review_classification"]
        == "unclassified_needs_manual_review"
    ]

    references = sorted(
        {
            int(candidate["clause_reference_candidate"])
            for candidate in candidates
        }
    )

    missing_numbers = sorted(
        set(range(1, max(references) + 1)) - set(references)
    ) if references else []

    result = {
        "source_document": data["source_document"],
        "candidate_count": len(candidates),
        "sequence_numbers_found": references,
        "sequence_numbers_missing_from_candidates": missing_numbers,
        "notice": (
            "Sequence gaps are review clues only. "
            "They do not prove clauses are missing from the source."
        ),
        "candidates": [
            {
                **candidate,
                "review_status": "needs_manual_source_verification",
            }
            for candidate in candidates
        ],
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_FILE.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Clause sequence audit generated.")
    print(f"Candidates requiring review: {len(candidates)}")
    print(f"Numbering gaps: {missing_numbers}")
    print(f"Output file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
