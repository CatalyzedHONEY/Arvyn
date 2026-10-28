from pathlib import Path

from app.ingestion.pdf_extractor import extract_pdf_text


def save_extracted_text() -> None:
    pdf_path = "data/regulatory/rbi_kyc_master_direction.pdf"
    output_path = Path("data/regulatory/rbi_kyc_extracted.txt")

    pages = extract_pdf_text(pdf_path)

    with output_path.open("w", encoding="utf-8") as file:
        for page in pages:
            file.write(f"\n{'=' * 30}\n")
            file.write(f"PAGE {page['page_number']}\n")
            file.write(f"{'=' * 30}\n\n")
            file.write(page["text"])
            file.write("\n")

    print("Text extraction saved successfully.")
    print(f"Pages processed: {len(pages)}")
    print(f"Output file: {output_path.resolve()}")
    print(f"Output size: {output_path.stat().st_size:,} bytes")


if __name__ == "__main__":
    save_extracted_text()