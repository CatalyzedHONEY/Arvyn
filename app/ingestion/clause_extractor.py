import json
import re
from pathlib import Path


INPUT_FILE = Path("data/regulatory/rbi_kyc_pages.json")
OUTPUT_FILE = Path("data/regulatory/rbi_kyc_clauses_preview.txt")

FOOTNOTE_PATTERN = re.compile(
    r"^\s*\d+\s+Amended vide circular\b",
    re.IGNORECASE,
)

CLAUSE_PATTERN = re.compile(
    r"^\s*(\d{1,3})\.\s+(.+)$"
)


def extract_page_entries(page):
    """Extract numbered entries while retaining their source page."""
    entries = []
    current = None

    for raw_line in page["text"].splitlines():
        line = raw_line.strip()

        if not line:
            continue

        # Skip amendment footnotes in the format observed on page 4.
        if FOOTNOTE_PATTERN.match(line):
            continue

        # Ignore isolated printed page numbers.
        if re.fullmatch(r"\d+", line):
            continue

        match = CLAUSE_PATTERN.match(line)

        if match:
            if current:
                current["text"] = " ".join(current["text"]).strip()
                entries.append(current)

            current = {
                "source_document": "RBI-KYC-MD-2016",
                "page_number": page["page_number"],
                "clause_number": match.group(1),
                "text": [match.group(2)],
            }

        elif current:
            current["text"].append(line)

    if current:
        current["text"] = " ".join(current["text"]).strip()
        entries.append(current)

    return entries


def main():
    pages = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    all_entries = []

    for page in pages:
        all_entries.extend(extract_page_entries(page))

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for entry in all_entries:
            file.write(f"Source: {entry['source_document']}\n")
            file.write(f"Page: {entry['page_number']}\n")
            file.write(f"Clause number: {entry['clause_number']}\n")
            file.write(f"Text: {entry['text']}\n")
            file.write("-" * 60 + "\n")

    print("Extraction completed.")
    print(f"Pages processed: {len(pages)}")
    print(f"Numbered entries found: {len(all_entries)}")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nFirst 10 entries:")
    for entry in all_entries[:10]:
        print(
            f"Page {entry['page_number']} | "
            f"Clause {entry['clause_number']} | "
            f"{entry['text'][:160]}"
        )


if __name__ == "__main__":
    main()