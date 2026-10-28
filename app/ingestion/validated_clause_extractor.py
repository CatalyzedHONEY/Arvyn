import json
import re
from pathlib import Path


INPUT_FILE = Path("data/regulatory/rbi_kyc_pages.json")
OUTPUT_FILE = Path("data/regulatory/rbi_kyc_extraction_review.json")


FOOTNOTE_PATTERN = re.compile(
    r"^\s*\d+\s+Amended vide circular\b",
    re.IGNORECASE,
)

NUMBERED_HEADING_PATTERN = re.compile(
    r"^\s*(\d{1,3})\.\s+(.+?)\s*$"
)

ROMAN_HEADING_PATTERN = re.compile(
    r"^\s*([ivxlcdm]+)\.\s+(.+?)\s*$",
    re.IGNORECASE,
)

ALPHABETIC_HEADING_PATTERN = re.compile(
    r"^\s*([a-z])\.\s+(.+?)\s*$",
    re.IGNORECASE,
)


def normalize_line(line: str) -> str:
    """Normalize whitespace without changing the source file."""
    return " ".join(line.split())


def extract_page_candidates(page: dict) -> list[dict]:
    """Extract possible clause headings for subsequent review."""
    candidates = []

    for line_number, raw_line in enumerate(
        page["text"].splitlines(),
        start=1,
    ):
        line = normalize_line(raw_line)

        if not line or FOOTNOTE_PATTERN.match(line):
            continue

        match = NUMBERED_HEADING_PATTERN.match(line)

        if match:
            reference = match.group(1)
            opening_text = match.group(2)

            # Keep numbered headings, but flag likely subclauses.
            if reference.isdigit():
                candidates.append(
                    {
                        "source_document": page["source_document"],
                        "source_page": page["page_number"],
                        "source_line": line_number,
                        "clause_reference_candidate": reference,
                        "opening_text": opening_text,
                        "candidate_type": "numbered",
                        "extraction_status": "needs_review",
                    }
                )
            continue

        roman_match = ROMAN_HEADING_PATTERN.match(line)

        if roman_match:
            candidates.append(
                {
                    "source_document": page["source_document"],
                    "source_page": page["page_number"],
                    "source_line": line_number,
                    "clause_reference_candidate": roman_match.group(1),
                    "opening_text": roman_match.group(2),
                    "candidate_type": "roman",
                    "extraction_status": "needs_review",
                }
            )
            continue

        alphabetic_match = ALPHABETIC_HEADING_PATTERN.match(line)

        if alphabetic_match:
            candidates.append(
                {
                    "source_document": page["source_document"],
                    "source_page": page["page_number"],
                    "source_line": line_number,
                    "clause_reference_candidate": alphabetic_match.group(1),
                    "opening_text": alphabetic_match.group(2),
                    "candidate_type": "alphabetic",
                    "extraction_status": "needs_review",
                }
            )

    return candidates


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    pages = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    candidates = []

    for page in pages:
        candidates.extend(extract_page_candidates(page))

    result = {
        "source_document": "RBI-KYC-MD-2016",
        "source_pages_processed": len(pages),
        "candidate_count": len(candidates),
        "notice": (
            "Candidates only. Clause boundaries and legal meaning "
            "have not been validated."
        ),
        "candidates": candidates,
    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_FILE.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Candidate extraction completed.")
    print(f"Pages processed: {len(pages)}")
    print(f"Candidates found: {len(candidates)}")
    print(f"Output file: {OUTPUT_FILE}")
    print("Status: All candidates require review.")

    print("\nFirst 10 candidates:")

    for candidate in candidates[:10]:
        print(
            f"Page {candidate['source_page']} | "
            f"Line {candidate['source_line']} | "
            f"Type {candidate['candidate_type']} | "
            f"{candidate['clause_reference_candidate']}. "
            f"{candidate['opening_text'][:120]}"
        )


if __name__ == "__main__":
    main()