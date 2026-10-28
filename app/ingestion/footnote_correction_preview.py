import json
import re
from pathlib import Path


INPUT_FILE = Path("data/regulatory/rbi_kyc_pages.json")
AUDIT_FILE = Path("data/regulatory/rbi_kyc_footnote_audit.json")

OUTPUT_FILE = Path(
    "data/regulatory/rbi_kyc_footnote_correction_preview.json"
)

ATTACHED_NUMBER_PATTERN = re.compile(
    r"\((?P<prefix>[a-z])\)\s*"
    r"(?P<number>\d{1,3})"
    r"(?P<word>[A-Z][a-z])",
    re.IGNORECASE,
)


def main():
    pages = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    audit = json.loads(
        AUDIT_FILE.read_text(encoding="utf-8")
    )

    confirmed_candidates = {
        (
            record["source_page"],
            record["source_line"],
            int(record["suspected_marker"]),
        )
        for record in audit["records"]
        if record["marker_matches_page_footnote"]
    }

    proposed_changes = []

    for page in pages:
        page_number = page["page_number"]

        for line_number, original_line in enumerate(
            page["text"].splitlines(),
            start=1,
        ):
            for match in ATTACHED_NUMBER_PATTERN.finditer(
                original_line
            ):
                number = int(match.group("number"))

                key = (page_number, line_number, number)

                if key not in confirmed_candidates:
                    continue

                proposed_line = (
                    original_line[:match.start("number")]
                    + original_line[match.end("number"):]
                )

                proposed_changes.append(
                    {
                        "source_document": page["source_document"],
                        "source_page": page_number,
                        "source_line": line_number,
                        "original_line": original_line,
                        "proposed_line": proposed_line,
                        "suspected_footnote_number": number,
                        "status": "proposed_change_needs_manual_review",
                    }
                )

    preview_keys = {
        (
            change["source_page"],
            change["source_line"],
            change["suspected_footnote_number"],
        )
        for change in proposed_changes
    }

    missing_keys = confirmed_candidates - preview_keys

    result = {
        "source_document": "RBI-KYC-MD-2016",
        "pages_processed": len(pages),
        "proposed_change_count": len(proposed_changes),
        "audit_match_count": len(confirmed_candidates),
        "missing_audit_match_count": len(missing_keys),
        "notice": (
            "Review preview only. Original page text remains untouched. "
            "Each proposed change must be checked against the original PDF."
        ),
        "proposed_changes": proposed_changes,
    }

    OUTPUT_FILE.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Correction preview regenerated.")
    print(f"Pages processed: {len(pages)}")
    print(f"Proposed changes: {len(proposed_changes)}")
    print(f"Audit matches: {len(confirmed_candidates)}")
    print(f"Missing audit matches: {len(missing_keys)}")
    print(f"Output file: {OUTPUT_FILE}")

    if missing_keys:
        print("\nMissing records:")
        for key in sorted(missing_keys):
            print(key)

    print("\nFirst 5 proposed changes:")

    for change in proposed_changes[:5]:
        print(
            f"Page {change['source_page']} | "
            f"Line {change['source_line']} | "
            f"Marker {change['suspected_footnote_number']}"
        )
        print(f"Original: {change['original_line']}")
        print(f"Proposed: {change['proposed_line']}")
        print()


if __name__ == "__main__":
    main()