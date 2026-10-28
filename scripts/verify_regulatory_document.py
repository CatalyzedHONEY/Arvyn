from app.db.models import RegulatoryDocument
from app.db.session import SessionLocal


def verify_regulatory_document():
    db = SessionLocal()

    try:
        documents = db.query(RegulatoryDocument).all()

        if not documents:
            print("No regulatory documents found.")
            return

        for document in documents:
            print("-" * 50)
            print(f"Database ID: {document.id}")
            print(f"Identifier: {document.document_identifier}")
            print(f"Title: {document.title}")
            print(f"Issuing Authority: {document.issuing_authority}")
            print(f"Source URL: {document.official_source_url}")
            print(f"Publication Date: {document.publication_date}")
            print(f"Effective Date: {document.effective_date}")
            print(f"Retrieved At: {document.retrieved_at}")

    finally:
        db.close()


if __name__ == "__main__":
    verify_regulatory_document()