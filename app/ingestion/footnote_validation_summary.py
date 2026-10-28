import json
from pathlib import Path


BASE_DIR = Path("data/regulatory")

AUDIT_FILE = BASE_DIR / "rbi_kyc_footnote_audit.json"
PREVIEW_FILE = BASE_DIR / "rbi_kyc_footnote_correction_preview.json"
MANUAL_REVIEW_FILE = BASE_DIR / "rbi_kyc_footnote_manual_review.json"
BATCH_REVIEW_FILE = BASE_DIR / "rbi_kyc_footnote_batch_review.json"
PAGES_FILE = BASE_DIR / "rbi_kyc_pages.json"

OUTPUT_FILE = BASE_DIR / "rbi_kyc_footnote_validation_summary.json"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    audit = load_json(AUDIT_FILE)
    preview = load_json(PREVIEW_FILE)
    manual_review = load_json(MANUAL_REVIEW_FILE)
    batch_review = load_json(BATCH_REVIEW_FILE)
    pages = load_json(PAGES_FILE)

    page_texts = {
        page["page_number"]: page["text"].splitlines()
        for page in pages
    }

    candidates = batch_review["candidates"]

    source_line_matches = 0
    unique_locations = set()

    for candidate in candidates:
        page_number = candidate["source_page"]
        line_number = candidate["source_line"]

        lines = page_texts.get(page_number, [])

        source_matches = (
            1 <= line_number <= len(lines)
            and lines[line_number - 1] == candidate["original_line"]
        )

        if source_matches:
            source_line_matches += 1

        unique_locations.add(
            (
                page_number,
                line_number,
                candidate["suspected_footnote_number"],
            )
        )

    visually_supported = sum(
        candidate["review_decision"]
        == "visually_supported_pending_final_audit"
        for candidate in candidates
    )

    pending = sum(
        candidate["review_decision"] == "pending_manual_review"
        for candidate in candidates
    )

    result = {
        "source_document": "RBI-KYC-MD-2016",
        "pages_processed": len(pages),
        "audit_candidate_count": len(audit["records"]),
        "preview_candidate_count": len(
            preview["proposed_changes"]
        ),
        "manual_review_record_count": len(
            manual_review["review_records"]
        ),
        "batch_review_record_count": len(candidates),
        "unique_candidate_locations": len(unique_locations),
        "original_lines_matching_extracted_source": (
            source_line_matches
        ),
        "visually_supported_user_reported": visually_supported,
        "pending_visual_review": pending,
        "independently_verified_corrections": 0,
        "automatic_corrections_applied": 0,
        "original_source_text_modified": False,
        "notice": (
            "Evidence summary only. Visual observations are "
            "user-reported. Candidates are not independently "
            "verified regulatory corrections. Original extracted "
            "text remains unchanged."
        ),
    }

    OUTPUT_FILE.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Footnote validation summary generated.")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"\nOutput file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()