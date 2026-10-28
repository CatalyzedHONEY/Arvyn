import json
import re
from collections import Counter
from pathlib import Path


INPUT_FILE = Path("data/regulatory/rbi_kyc_pages.json")
OUTPUT_FILE = Path("data/regulatory/rbi_kyc_numbering_review.json")


PATTERNS = {
    "decimal_number": re.compile(r"^\s*\d{1,3}\.\s+\S"),
    "lettered_parenthesis": re.compile(r"^\s*\([a-z]\)\s+\S", re.IGNORECASE),
    "roman_parenthesis": re.compile(r"^\s*\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\)\s+\S", re.IGNORECASE),
    "roman_period": re.compile(r"^\s*(?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\.\s+\S", re.IGNORECASE),
    "letter_period": re.compile(r"^\s*[a-z]\.\s+\S", re.IGNORECASE),
    "amendment_footnote": re.compile(r"^\s*\d+\s+Amended vide circular\b", re.IGNORECASE),
}


def main():
    pages = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

    counts = Counter()
    examples = {name: [] for name in PATTERNS}
    unmatched_lines = []

    for page in pages:
        for line_number, raw_line in enumerate(
            page["text"].splitlines(),
            start=1,
        ):
            line = " ".join(raw_line.split())

            if not line:
                continue

            matched_pattern = None

            for pattern_name, pattern in PATTERNS.items():
                if pattern.match(line):
                    matched_pattern = pattern_name
                    counts[pattern_name] += 1

                    if len(examples[pattern_name]) < 10:
                        examples[pattern_name].append(
                            {
                                "page": page["page_number"],
                                "line": line_number,
                                "text": line[:250],
                            }
                        )
                    break

            if matched_pattern is None:
                # Keep only lines that look like possible numbering,
                # rather than collecting every ordinary text line.
                if re.match(r"^\s*(?:\d+|[a-z]|[ivx]+)[.)]\s", line, re.IGNORECASE):
                    unmatched_lines.append(
                        {
                            "page": page["page_number"],
                            "line": line_number,
                            "text": line[:250],
                        }
                    )

    report = {
        "source_document": "RBI-KYC-MD-2016",
        "pages_reviewed": len(pages),
        "pattern_counts": dict(counts),
        "examples": examples,
        "unmatched_numbering_examples": unmatched_lines[:50],
        "notice": (
            "Pattern counts are diagnostic only. They do not establish "
            "clause boundaries or identify verified compliance requirements."
        ),
    }

    OUTPUT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Numbering review completed.")
    print(f"Pages reviewed: {len(pages)}")
    print("\nPattern counts:")

    for pattern_name, count in counts.most_common():
        print(f"{pattern_name}: {count}")

    print(f"\nReview report: {OUTPUT_FILE}")
    print(f"Unmatched numbering examples: {len(unmatched_lines[:50])}")


if __name__ == "__main__":
    main()