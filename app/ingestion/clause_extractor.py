import json
import re
from pathlib import Path

INPUT_FILE = Path("data/regulatory/rbi_kyc_pages.json")
OUTPUT_FILE = Path("data/regulatory/rbi_kyc_clauses_preview.txt")
AUDIT_FILE = Path("data/regulatory/rbi_kyc_clause_extraction_audit.json")

FOOTNOTE_PATTERN = re.compile(
    r"^\s*\d+\s+(?:Amended vide circular|Deleted vide circular|"
    r"Inserted vide circular|Substituted vide circular)\b",
    re.IGNORECASE,
)

CLAUSE_PATTERN = re.compile(r"^\s*(\d{1,3})\.\s+(.+)$")

# Detect headings even when OCR removes the space after "Chapter VI".
HEADING_PATTERN = re.compile(
    r"^\s*(?:Chapter\s+[IVXLCDM]+\b|"
    r"Chapter[IVXLCDM]+\b|"
    r"Part\s+[IVXLCDM0-9]+\b|"
    r"Part[IVXLCDM0-9]+\s*[-–])",
    re.IGNORECASE,
)

INCOMPLETE_ENDINGS = (
    " of", " to", " for", " by", " with", " and", " or", " the",
    " customer", " following", " as", " in", " from", " that",
    " which", " shall", " must", " where", " if", " under",
    " subject to", " upon", " without", " relating to",
)


def normalize_spacing(text):
    text = re.sub(r"\s+", " ", text).strip()

    # Repair only clear OCR spacing artifacts; do not rewrite legal wording.
    text = re.sub(r"\bnotbe\b", "not be", text, flags=re.IGNORECASE)
    text = re.sub(r"\brecord-\s*keepingrequirements\b",
                  "record-keeping requirements", text, flags=re.IGNORECASE)
    text = re.sub(r"\bcustomerdue\b", "customer due", text, flags=re.IGNORECASE)

    return text


def looks_incomplete(text):
    cleaned = text.rstrip()
    if not cleaned:
        return True

    if cleaned.endswith(("-", "—", ":", ";", ",")):
        return True

    lowered = cleaned.lower()
    return any(lowered.endswith(ending) for ending in INCOMPLETE_ENDINGS)


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    pages = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    entries = []
    current = None

    def finish_current():
        nonlocal current

        if current is None:
            return

        text = normalize_spacing(" ".join(current.pop("_parts")))
        current["text"] = text
        current["needs_manual_review"] = looks_incomplete(text)
        current["review_reason"] = (
            "Possible incomplete ending; verify against the original document."
            if current["needs_manual_review"]
            else None
        )
        entries.append(current)
        current = None

    for page in pages:
        page_number = page["page_number"]

        for raw_line in page["text"].splitlines():
            line = raw_line.strip()

            if not line or re.fullmatch(r"\d+", line):
                continue

            if FOOTNOTE_PATTERN.match(line):
                continue

            # A chapter or part heading ends the previous clause.
            if HEADING_PATTERN.match(line):
                finish_current()
                continue

            match = CLAUSE_PATTERN.match(line)

            if match:
                finish_current()
                current = {
                    "source_document": "RBI-KYC-MD-2016",
                    "page_number": page_number,
                    "clause_number": match.group(1),
                    "_parts": [match.group(2)],
                }
            elif current is not None:
                current["_parts"].append(line)

    finish_current()

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for entry in entries:
            file.write(f"Source: {entry['source_document']}\n")
            file.write(f"Page: {entry['page_number']}\n")
            file.write(f"Clause number: {entry['clause_number']}\n")
            file.write(f"Needs manual review: {entry['needs_manual_review']}\n")
            file.write(f"Text: {entry['text']}\n")
            file.write("-" * 60 + "\n")

    audit = {
        "source_file": str(INPUT_FILE),
        "pages_processed": len(pages),
        "numbered_entries_found": len(entries),
        "entries_flagged_for_manual_review": sum(
            entry["needs_manual_review"] for entry in entries
        ),
        "entries": entries,
        "note": (
            "Cross-page extraction with chapter/part heading boundaries. "
            "Completeness flags are heuristic; verify against the source."
        ),
    }

    AUDIT_FILE.write_text(
        json.dumps(audit, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    target = next(
        (
            entry for entry in entries
            if entry["page_number"] == 22 and entry["clause_number"] == "14"
        ),
        None,
    )

    print("Extraction preview regenerated.")
    print(f"Pages processed: {len(pages)}")
    print(f"Numbered entries found: {len(entries)}")
    print(f"Entries flagged for review: {audit['entries_flagged_for_manual_review']}")
    print(f"Preview: {OUTPUT_FILE}")
    print(f"Audit: {AUDIT_FILE}")

    if target:
        print("\nClause 14 verification:")
        print(f"Length: {len(target['text'])}")
        print(f"Contains condition (e): {'(e)' in target['text']}")
        print(
            "Contains next chapter heading:",
            "Customer Due Diligence (CDD) Procedure" in target["text"],
        )
        print("Text ending:", target["text"][-250:])


if __name__ == "__main__":
    main()
