import json
from pathlib import Path


PREVIEW_FILE = Path(
    "data/regulatory/rbi_kyc_footnote_correction_preview.json"
)

PAGES_FILE = Path(
    "data/regulatory/rbi_kyc_pages.json"
)

OUTPUT_FILE = Path(
    "data/regulatory/rbi_kyc_footnote_manual_review.json"
)


def main():
    preview = json.loads(
        PREVIEW_FILE.read_text(encoding="utf-8")
    )

    pages = json.loads(
        PAGES_FILE.read_text(encoding="utf-8")
    )

    page_texts = {
        page["page_number"]: page["text"]
        for page in pages
    }

    review_records = []

    for change in preview["proposed_changes"]:
        page_number = change["source_page"]
        line_number = change["source_line"]

        original_line = change["original_line"]
        proposed_line = change["proposed_line"]

        page_text = page_texts.get(page_number)

        if page_text is None:
            source_line = None
            context_lines = []
            source_line_matches = False
        else:
            lines = page_text.splitlines()

            if 1 <= line_number <= len(lines):
                source_line = lines[line_number - 1]
                source_line_matches = (
                    source_line == original_line
                )

                start = max(0, line_number - 4)
                end = min(len(lines), line_number + 3)

                context_lines = [
                    {
                        "line_number": index + 1,
                        "text": lines[index],
                    }
                    for index in range(start, end)
                ]
            else:
                source_line = None
                context_lines = []
                source_line_matches = False

        review_records.append(
            {
                "source_document": change["source_document"],
                "source_page": page_number,
                "source_line": line_number,
                "suspected_footnote_number": (
                    change["suspected_footnote_number"]
                ),
                "original_line": original_line,
                "proposed_line": proposed_line,
                "source_line_matches_original": (
                    source_line_matches
                ),
                "source_line_from_pages": source_line,
                "surrounding_context": context_lines,
                "original_pdf_verified": False,
                "review_decision": "pending_manual_review",
                "review_notes": "",
            }
        )

    result = {
        "source_document": preview["source_document"],
        "records_to_review": len(review_records),
        "source_line_match_count": sum(
            record["source_line_matches_original"]
            for record in review_records
        ),
        "original_pdf_verified_count": 0,
        "notice": (
            "Manual-review aid only. Context is taken from the "
            "existing extracted page text. The original PDF must "
            "be checked before any correction is accepted. "
            "No source text has been modified."
        ),
        "review_records": review_records,
    }

    OUTPUT_FILE.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Manual-review report generated.")
    print(f"Records to review: {len(review_records)}")
    print(
        "Source-line matches: "
        f"{result['source_line_match_count']}"
    )
    print("Original PDF verifications: 0")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nFirst 3 records:")

    for record in review_records[:3]:
        print(
            f"\nPage {record['source_page']} | "
            f"Line {record['source_line']} | "
            f"Suspected marker: "
            f"{record['suspected_footnote_number']}"
        )

        print(
            "Source line matches original: "
            f"{record['source_line_matches_original']}"
        )

        for context in record["surrounding_context"]:
            print(
                f"  {context['line_number']}: "
                f"{context['text']}"
            )


if __name__ == "__main__":
    main()