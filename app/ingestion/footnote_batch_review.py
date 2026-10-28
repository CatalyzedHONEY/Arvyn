import json
from pathlib import Path


INPUT_FILE = Path(
    "data/regulatory/rbi_kyc_footnote_batch_review.json"
)

OUTPUT_FILE = Path(
    "data/regulatory/rbi_kyc_footnote_batch_review.json"
)


# Candidates you reported as having a superscript marker
# and a corresponding footnote in the original PDF.
VISUALLY_SUPPORTED_MARKERS = {
    2, 3, 36, 37, 38, 39, 40, 41, 42, 43, 44,
    47, 48, 49, 51, 53,
    76, 77, 78, 80, 86, 87, 89, 90, 91, 92,
    94, 95, 96, 97, 99, 100, 101, 102, 103, 105,
    106, 109, 132, 139, 140, 143, 149, 153, 161,
}


def main():
    data = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    supported_count = 0
    pending_count = 0

    for candidate in data["candidates"]:
        marker = candidate["suspected_footnote_number"]

        if marker in VISUALLY_SUPPORTED_MARKERS:
            candidate["visual_marker_check"] = (
                "superscript_reported_by_user"
            )
            candidate["matching_footnote_check"] = (
                "reported_found_by_user"
            )
            candidate["review_decision"] = (
                "visually_supported_pending_final_audit"
            )
            candidate["review_notes"] = (
                "User reported observing a superscript marker "
                "and corresponding footnote in the original PDF. "
                "Observation has not been independently verified."
            )
            supported_count += 1

        else:
            candidate["visual_marker_check"] = "pending"
            candidate["matching_footnote_check"] = "pending"
            candidate["review_decision"] = (
                "pending_manual_review"
            )
            candidate["review_notes"] = (
                "Awaiting visual inspection of the original PDF."
            )
            pending_count += 1

    data["user_reported_visual_support_count"] = supported_count
    data["pending_review_count"] = pending_count
    data["notice"] = (
        "Review observations are user-reported and not "
        "independently verified. No regulatory source text "
        "has been modified. Visual support alone does not "
        "authorize automatic correction."
    )

    OUTPUT_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Review observations recorded.")
    print(f"Total candidates: {len(data['candidates'])}")
    print(f"Visually supported (user-reported): {supported_count}")
    print(f"Pending review: {pending_count}")
    print("Rejected candidates: 0")
    print(f"Output file: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()