import json
import re
from pathlib import Path


INPUT_FILE = Path("data/regulatory/rbi_kyc_pages.json")
OUTPUT_FILE = Path("data/regulatory/rbi_kyc_footnote_audit.json")

FOOTNOTE_PATTERN = re.compile(
    r"^\s*(\d+)\s+(?:Amended|Inserted|Substituted|Omitted)\b",
    re.IGNORECASE,
)

ATTACHED_NUMBER_PATTERN = re.compile(
    r"\((?P<marker>[a-z])\)\s*(?P<number>\d{1,3})(?P<word>[A-Z][a-z])",
    re.IGNORECASE,
)


def main():
    pages = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    audit_records = []

    for page in pages:
        lines = page["text"].splitlines()

        footnote_numbers = set()

        for line in lines:
            match = FOOTNOTE_PATTERN.match(line)

            if match:
                footnote_numbers.add(int(match.group(1)))

        for line_number, line in enumerate(lines, start=1):
            for match in ATTACHED_NUMBER_PATTERN.finditer(line):
                number = int(match.group("number"))

                audit_records.append(
                    {
                        "source_document": page["source_document"],
                        "source_page": page["page_number"],
                        "source_line": line_number,
                        "original_text": line.strip(),
                        "suspected_marker": number,
                        "marker_matches_page_footnote": (
                            number in footnote_numbers
                        ),
                        "extraction_status": (
                            "likely_footnote_needs_review"
                            if number in footnote_numbers
                            else "unverified_number_needs_review"
                        ),
                    }
                )

    report = {
        "source_document": "RBI-KYC-MD-2016",
        "pages_reviewed": len(pages),
        "suspected_attached_numbers": len(audit_records),
        "notice": (
            "Audit only. No source text was modified. "
            "Matching a footnote number is evidence for review, "
            "not proof that removing it is safe."
        ),
        "records": audit_records,
    }

    OUTPUT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    matched = sum(
        record["marker_matches_page_footnote"]
        for record in audit_records
    )

    print("Footnote audit completed.")
    print(f"Pages reviewed: {len(pages)}")
    print(f"Suspected attached numbers: {len(audit_records)}")
    print(f"Matching page footnotes: {matched}")
    print(f"Review report: {OUTPUT_FILE}")

    print("\nFirst 10 findings:")

    for record in audit_records[:10]:
        print(
            f"Page {record['source_page']} | "
            f"Number {record['suspected_marker']} | "
            f"Page-footnote match: "
            f"{record['marker_matches_page_footnote']} | "
            f"{record['original_text'][:140]}"
        )


if __name__ == "__main__":
    main()