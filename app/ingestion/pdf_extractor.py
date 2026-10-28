from pathlib import Path

from pypdf import PdfReader


def extract_pdf_text(pdf_path: str) -> list[dict]:
    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    reader = PdfReader(str(path))
    extracted_pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        extracted_pages.append(
            {
                "page_number": page_number,
                "text": text.strip(),
            }
        )

    return extracted_pages


if __name__ == "__main__":
    pdf_path = "data/regulatory/rbi_kyc_master_direction.pdf"

    pages = extract_pdf_text(pdf_path)

    pages_with_text = sum(1 for page in pages if page["text"])
    total_characters = sum(len(page["text"]) for page in pages)

    print(f"Total PDF pages: {len(pages)}")
    print(f"Pages containing text: {pages_with_text}")
    print(f"Total extracted characters: {total_characters}")

    print("\nFirst page preview:")
    print(pages[0]["text"][:1000])