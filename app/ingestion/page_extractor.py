import json
from pathlib import Path

from app.ingestion.pdf_extractor import extract_pdf_text


PDF_PATH = "data/regulatory/rbi_kyc_master_direction.pdf"
OUTPUT_PATH = Path("data/regulatory/rbi_kyc_pages.json")


def main():
    pages = extract_pdf_text(PDF_PATH)

    records = []

    for page in pages:
        records.append(
            {
                "source_document": "RBI-KYC-MD-2016",
                "page_number": page["page_number"],
                "text": page["text"],
            }
        )

    OUTPUT_PATH.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Page-level extraction completed.")
    print(f"Pages processed: {len(records)}")
    print(f"Output file: {OUTPUT_PATH}")
    print(f"Output size: {OUTPUT_PATH.stat().st_size:,} bytes")

    if records:
        print("\nFirst page record:")
        print(f"Source: {records[0]['source_document']}")
        print(f"Page: {records[0]['page_number']}")
        print(f"Text preview: {records[0]['text'][:250]}")


if __name__ == "__main__":
    main()